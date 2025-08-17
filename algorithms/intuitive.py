#!/usr/bin/env python3
import numpy as np
import pandas as pd
from pathlib import Path

# Cost multipliers
CHI = 3.0
ALPHA = 1.0
DELTA = 2.0


def _load_excel(path: Path):
	if not path.exists():
		return None, None, None
	flow_excel = pd.read_excel(path, sheet_name='w', index_col=0)
	costs_excel = pd.read_excel(path, sheet_name='c', index_col=0)
	hubcosts_excel = pd.read_excel(path, sheet_name='f', header=None)
	flow_matrix = flow_excel.to_numpy()
	cost_matrix = costs_excel.to_numpy()
	fixed_costs = hubcosts_excel[1].to_numpy()
	return flow_matrix, cost_matrix, fixed_costs


def _synthetic(n: int = 10, seed: int = 42):
	rng = np.random.default_rng(seed)
	flow = rng.integers(0, 50, size=(n, n)).astype(float)
	np.fill_diagonal(flow, 0)
	# symmetric-ish costs, positive
	coords = rng.random((n, 2))
	dist = np.sqrt(((coords[:, None, :] - coords[None, :, :]) ** 2).sum(-1))
	costs = (10 + 90 * dist / dist.max())
	fixed = 1000 + 500 * rng.random(n)
	return flow, costs, fixed


def select_hubs(flow_matrix, fixed_costs, n_hubs):
	"""
	Heuristic hub score selection:
	score_k = (betweenness_k * total_flow_k) / fixed_costs[k]
	"""
	n = flow_matrix.shape[0]
	# total flow per node
	out_flow = flow_matrix.sum(axis=1)
	in_flow = flow_matrix.sum(axis=0)
	total_flow = out_flow + in_flow
	# inverse-flow distance matrix (bigger flow => smaller distance)
	dist = 1.0 / (flow_matrix + 1e-10)
	np.fill_diagonal(dist, 0.0)
	# all-pairs shortest paths (Floyd–Warshall style)
	for k in range(n):
		for i in range(n):
			for j in range(n):
				via = dist[i, k] + dist[k, j]
				if dist[i, j] > via:
					dist[i, j] = via
	# closeness-like centrality
	avg_dist = dist.sum(axis=1) / np.maximum(1, (n - 1))
	betweenness = np.where(avg_dist > 0, 1.0 / avg_dist, 0.0)
	# hub score
	hub_scores = (betweenness * total_flow) / np.maximum(1e-12, fixed_costs)
	print("Hub scores per node:", np.round(hub_scores, 4))
	# pick top n by score
	return np.argsort(hub_scores)[-n_hubs:][::-1].tolist()


def compute_total_cost(flow_matrix, cost_matrix, hubs, fixed_costs):
	"""
	Total cost = sum_{i!=j} flow[i,j] * min_{k,l in hubs} [CHI*c[i,k] + ALPHA*c[k,l] + DELTA*c[l,j]] + sum_{k in hubs} f[k]
	"""
	n = flow_matrix.shape[0]
	total = 0.0
	for i in range(n):
		for j in range(n):
			if i == j:
				continue
			best = float('inf')
			for k in hubs:
				for l in hubs:
					cost = (CHI * cost_matrix[i, k] + ALPHA * cost_matrix[k, l] + DELTA * cost_matrix[l, j])
					if cost < best:
						best = cost
			total += flow_matrix[i, j] * best
	# fixed costs
	total += fixed_costs[hubs].sum()
	return float(total)


def main():
	data_xlsx = Path(__file__).resolve().parents[1] / 'data' / 'input.xlsx'
	flow, costs, fixed = _load_excel(data_xlsx)
	if flow is None:
		print(f"No Excel at {data_xlsx}, generating synthetic demo data.")
		flow, costs, fixed = _synthetic(n=10)

	best_cost = float('inf')
	best_hubs = []
	best_n = 0
	n_nodes = flow.shape[0]
	for n_hubs in range(1, n_nodes + 1):
		hubs = select_hubs(flow, fixed, n_hubs)
		cost = compute_total_cost(flow, costs, hubs, fixed)
		print(f"{n_hubs} hubs - cost: {cost:,.3f}")
		if cost < best_cost:
			best_cost = cost
			best_hubs = hubs
			best_n = n_hubs
	print()
	print(f"Optimal number of hubs: {best_n}")
	print(f"Selected hubs: {best_hubs}")
	print(f"Minimum total cost: {best_cost:,.3f}")


if __name__ == '__main__':
	main() 