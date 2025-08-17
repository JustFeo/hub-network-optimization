#!/usr/bin/env python3
import time
from pathlib import Path
import numpy as np
import pandas as pd
import pulp as lp

CHI = 3.0
ALPHA = 1.0
DELTA = 2.0


def _load_excel(path: Path):
    if not path.exists():
        return None, None, None
    flow = pd.read_excel(path, sheet_name='w', index_col=0).to_numpy()
    costs = pd.read_excel(path, sheet_name='c', index_col=0).to_numpy()
    fixed = pd.read_excel(path, sheet_name='f', header=None)[1].to_numpy()
    return flow, costs, fixed


def _synthetic(n: int = 10, seed: int = 0):
    rng = np.random.default_rng(seed)
    flow = rng.integers(0, 50, size=(n, n)).astype(float)
    np.fill_diagonal(flow, 0)
    coords = rng.random((n, 2))
    dist = np.sqrt(((coords[:, None, :] - coords[None, :, :]) ** 2).sum(-1))
    costs = 10 + 40 * dist / dist.max()
    fixed = 1000 + 500 * rng.random(n)
    return flow, costs, fixed


def _best_solver():
    try:
        return lp.GUROBI_CMD(msg=False)
    except Exception:
        return lp.PULP_CBC_CMD(msg=False)


def solve(flow, costs, fixed):
    n = flow.shape[0]
    # Precompute route costs
    route_cost = {}
    for i in range(n):
        for j in range(n):
            for k in range(n):
                for l in range(n):
                    route_cost[(i, k, l, j)] = CHI * costs[i, k] + ALPHA * costs[k, l] + DELTA * costs[l, j]

    prob = lp.LpProblem("hub_ilp", lp.LpMinimize)
    routes = lp.LpVariable.dicts("x", [(i, k, l, j) for i in range(n) for k in range(n) for l in range(n) for j in range(n)], cat='Binary')
    y = lp.LpVariable.dicts("y", [(i, k) for i in range(n) for k in range(n)], cat='Binary')

    # Objective
    transport = lp.lpSum(flow[i, j] * route_cost[(i, k, l, j)] * routes[(i, k, l, j)]
                         for i in range(n) for j in range(n) for k in range(n) for l in range(n))
    open_cost = lp.lpSum(fixed[k] * y[(k, k)] for k in range(n))
    prob += transport + open_cost

    # Each node assigned to exactly one hub
    for i in range(n):
        prob += lp.lpSum(y[(i, k)] for k in range(n)) == 1

    # Route activation: only if i→k and j→l are active
    for i in range(n):
        for j in range(n):
            for k in range(n):
                for l in range(n):
                    prob += routes[(i, k, l, j)] >= y[(i, k)] + y[(j, l)] - 1

    # Self-route allowed only if hub is open
    for i in range(n):
        prob += routes[(i, i, i, i)] <= y[(i, i)]

    # Only assign to open hubs
    for i in range(n):
        for k in range(n):
            prob += y[(i, k)] <= y[(k, k)]

    solver = _best_solver()
    prob.solve(solver)

    status = lp.LpStatus[prob.status]
    obj = float(lp.value(prob.objective)) if prob.status == 1 else None

    hubs = [k for k in range(n) if y[(k, k)].value() == 1]
    return status, obj, hubs


def main():
    start = time.perf_counter()
    data_xlsx = Path(__file__).resolve().parents[1] / 'data' / 'input_small.xlsx'
    flow, costs, fixed = _load_excel(data_xlsx)
    if flow is None:
        print(f"No Excel at {data_xlsx}, using synthetic demo data.")
        flow, costs, fixed = _synthetic(n=10)

    status, obj, hubs = solve(flow, costs, fixed)
    print("Status:", status)
    if obj is not None:
        print(f"Total costs: {obj:,.3f}")
    print("Hubs:", hubs)
    print(f"Elapsed: {time.perf_counter() - start:.2f}s")


if __name__ == '__main__':
    main() 