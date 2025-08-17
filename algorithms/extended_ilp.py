#!/usr/bin/env python3
import time
from pathlib import Path
import numpy as np
import pandas as pd
import pulp as lp

# Cost multipliers
CHI = 3.0
ALPHA = 1.0
DELTA = 2.0

# Time parameters (minutes)
HUB_SORT_MINUTES = 2.0   # h
HUB_UPGRADE_SAVING = 1.0 # H (per parcel)
MAX_ROUTE_TIME = 300.0   # M


def _load_excel(path_costs: Path, path_times: Path | None = None):
    if not path_costs.exists():
        return None
    data = {}
    flow = pd.read_excel(path_costs, sheet_name='w', index_col=0).to_numpy()
    costs = pd.read_excel(path_costs, sheet_name='c', index_col=0).to_numpy()
    fixed = pd.read_excel(path_costs, sheet_name='f', header=None)[1].to_numpy()
    data['flow'] = flow
    data['costs'] = costs
    data['fixed'] = fixed
    if path_times and path_times.exists():
        times = pd.read_excel(path_times, sheet_name='t', index_col=0).to_numpy()
        data['times'] = times
    return data


def _synthetic(n: int = 10, seed: int = 1):
    rng = np.random.default_rng(seed)
    flow = rng.integers(0, 50, size=(n, n)).astype(float)
    np.fill_diagonal(flow, 0)
    coords = rng.random((n, 2))
    dist = np.sqrt(((coords[:, None, :] - coords[None, :, :]) ** 2).sum(-1))
    costs = 10 + 40 * dist / dist.max()
    # create time roughly proportional to distance (minutes)
    times = 5 + 55 * dist / (dist.max() + 1e-9)
    fixed = 1000 + 500 * rng.random(n)
    upgrade = 600.0 + 200.0 * rng.random(n)  # F_k
    return dict(flow=flow, costs=costs, times=times, fixed=fixed, upgrade=upgrade)


def _best_solver():
    try:
        return lp.GUROBI_CMD(msg=False)
    except Exception:
        return lp.PULP_CBC_CMD(msg=False)


def solve(flow, costs, times, fixed, upgrade, h: float, H: float, M: float):
    n = flow.shape[0]
    # Precompute route costs and times
    rcost = {}
    rtime = {}
    for i in range(n):
        for j in range(n):
            for k in range(n):
                for l in range(n):
                    rcost[(i, k, l, j)] = CHI * costs[i, k] + ALPHA * costs[k, l] + DELTA * costs[l, j]
                    rtime[(i, k, l, j)] = times[i, k] + times[k, l] + times[l, j]

    prob = lp.LpProblem("hub_ilp_extended", lp.LpMinimize)

    # Decision variables
    x = lp.LpVariable.dicts("x", [(i, k, l, j) for i in range(n) for k in range(n) for l in range(n) for j in range(n)], cat='Binary')
    y = lp.LpVariable.dicts("y", [(i, k) for i in range(n) for k in range(n)], cat='Binary')
    # p_{i,k,j} indicates both i and j assigned to k
    p = lp.LpVariable.dicts("p", [(i, k, j) for i in range(n) for k in range(n) for j in range(n)], cat='Binary')
    # q_{i,k,j} indicates same as p and hub k upgraded
    q = lp.LpVariable.dicts("q", [(i, k, j) for i in range(n) for k in range(n) for j in range(n)], cat='Binary')
    # u_k indicates hub k upgraded (q_{k,k,k})
    u = lp.LpVariable.dicts("u", [k for k in range(n)], cat='Binary')

    # Objective: transport + fixed hub open + upgrade
    transport = lp.lpSum(flow[i, j] * rcost[(i, k, l, j)] * x[(i, k, l, j)]
                         for i in range(n) for j in range(n) for k in range(n) for l in range(n))
    open_cost = lp.lpSum(fixed[k] * y[(k, k)] for k in range(n))
    upgrade_cost = lp.lpSum(upgrade[k] * u[k] for k in range(n))
    prob += transport + open_cost + upgrade_cost

    # Assignment
    for i in range(n):
        prob += lp.lpSum(y[(i, k)] for k in range(n)) == 1

    # x activation
    for i in range(n):
        for j in range(n):
            for k in range(n):
                for l in range(n):
                    prob += x[(i, k, l, j)] >= y[(i, k)] + y[(j, l)] - 1

    # self-route implies hub open
    for k in range(n):
        prob += x[(k, k, k, k)] <= y[(k, k)]

    # assign only to open hubs
    for i in range(n):
        for k in range(n):
            prob += y[(i, k)] <= y[(k, k)]

    # p constraints
    for i in range(n):
        for k in range(n):
            for j in range(n):
                prob += p[(i, k, j)] <= y[(i, k)]
                prob += p[(i, k, j)] <= y[(j, k)]
                prob += p[(i, k, j)] >= y[(i, k)] + y[(j, k)] - 1

    # q constraints (link to upgrade u_k)
    for i in range(n):
        for k in range(n):
            for j in range(n):
                prob += q[(i, k, j)] <= p[(i, k, j)]
                prob += q[(i, k, j)] <= u[k]
                prob += q[(i, k, j)] >= p[(i, k, j)] + u[k] - 1

    # Time constraints per OD pair (i,j)
    # rtime part + hub sorting time proportional to total flow on used hubs
    for i in range(n):
        for j in range(n):
            travel_time = lp.lpSum(x[(i, k, l, j)] * rtime[(i, k, l, j)] for k in range(n) for l in range(n))
            # total flow touching first hub k with i: sum over s,r of w[s,r] * p[i,k,s]
            # and touching second hub l with j: sum over r,s of w[r,s] * p[j,k,s]
            hub_time = lp.lpSum(
                times_term for times_term in [
                    lp.lpSum(flow[s, r] * (h * p[(i, k, s)] - H * q[(i, k, s)]) for k in range(n) for s in range(n) for r in range(n)),
                    lp.lpSum(flow[r, s] * (h * p[(j, k, s)] - H * q[(j, k, s)]) for k in range(n) for r in range(n) for s in range(n)),
                ]
            )
            prob += travel_time + hub_time <= M

    solver = _best_solver()
    prob.solve(solver)

    status = lp.LpStatus[prob.status]
    obj = float(lp.value(prob.objective)) if prob.status == 1 else None

    hubs = [k for k in range(n) if y[(k, k)].value() == 1]
    upgrades = [k for k in range(n) if u[k].value() == 1]
    return status, obj, hubs, upgrades


def main():
    start = time.perf_counter()
    base = Path(__file__).resolve().parents[1] / 'data'
    data = _load_excel(base / 'input_extended_costs.xlsx', base / 'input_extended_times.xlsx')
    if data is None:
        print("No Excel found, using synthetic demo data.")
        data = _synthetic(n=8)
    flow = data['flow']
    costs = data['costs']
    times = data.get('times', None)
    if times is None:
        # derive times from costs as a proxy
        times = (costs - costs.min()) / (costs.max() - costs.min() + 1e-9) * 60 + 5
    fixed = data['fixed']
    upgrade = data.get('upgrade', np.full(flow.shape[0], 800.0))

    status, obj, hubs, upgrades = solve(flow, costs, times, fixed, upgrade, HUB_SORT_MINUTES, HUB_UPGRADE_SAVING, MAX_ROUTE_TIME)
    print("Status:", status)
    if obj is not None:
        print(f"Total costs: {obj:,.3f}")
    print("Hubs:", hubs)
    print("Upgraded hubs:", upgrades)
    print(f"Elapsed: {time.perf_counter() - start:.2f}s")


if __name__ == '__main__':
    main() 