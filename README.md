# Hub Network Optimization

This project contains three Python implementations for selecting hub locations and routing parcel flows in a network:

- Intuitive heuristic based on a hub score combining total flow, closeness centrality, and fixed hub costs
- Original Integer Linear Programming (ILP) model
- Extended ILP model with route-time constraints and optional hub upgrades

## Variables and parameters (symbols)
- `w[i,j]` (flow): number of parcels from node `i` to node `j`
- `c[i,j]` (cost): base cost to transport one parcel from `i` to `j`
- `f[i]` (fixed cost): cost to open a hub at node `i`
- `CHI`, `ALPHA`, `DELTA`: cost multipliers for, respectively, pickup `i→k`, hub-to-hub `k→l`, and delivery `l→j`

Extended model adds:
- `t[i,j]` (time): travel time from `i` to `j` in minutes
- `h` (minutes): sort time per parcel at a normal hub
- `H` (minutes): time saved per parcel at an upgraded hub
- `M` (minutes): maximum allowed time per route
- `F[i]` (upgrade cost): cost to upgrade hub `i`

## Repository layout
- `algorithms/intuitive.py`: heuristic hub-selection and cost evaluation
- `algorithms/original_ilp.py`: original ILP model
- `algorithms/extended_ilp.py`: ILP with time constraint and optional upgrades
- `data/`: place your Excel/CSV inputs here (ignored by git by default)
- `report/REPORT.md`: full report (Dutch)

## Data format
If you have Excel inputs, the scripts look for files in `data/` with sheets:
- `w`: flows matrix (square, indexed 1..n)
- `c`: costs matrix (square, indexed 1..n)
- `f`: fixed hub costs (2-column table, second column used)

If no files are found, scripts can generate small synthetic matrices so you can run end-to-end.

## Quickstart
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run heuristic
time python algorithms/intuitive.py

# Run original ILP (falls back to CBC if GUROBI not available)
time python algorithms/original_ilp.py

# Run extended ILP (with time constraint and upgrades)
time python algorithms/extended_ilp.py
```

You can customize constants (e.g., `CHI`, `ALPHA`, `DELTA`, `M`, `h`, `H`) at the top of each script.

## License
MIT (see `LICENSE`). 