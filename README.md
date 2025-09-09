Traffic Modelling for Infrastructure Optimisation

A hackathon project to build a map-overlay traffic model with junction nodes and neighbourhood simplification into supernodes. We store flow time-series at nodes/supernodes, run simple analyses (graph algorithms, sensor placement metrology), and visualise on a map.

Quickstart

1) Create and activate a virtual environment

```bash
python -m venv .venv
. .venv/bin/activate  # Windows: .venv\\Scripts\\activate
```

2) Install dependencies

```bash
pip install -r requirements.txt
```

3) Try the CLI

```bash
python -m traffic_model.cli --help
python -m traffic_model.cli build --place "Dublin, Ireland" --out data/processed/dublin.graphml
python -m traffic_model.cli simplify --in data/processed/dublin.graphml --out data/processed/dublin_simplified.graphml
python -m traffic_model.cli attach-flow --graph data/processed/dublin_simplified.graphml --flows examples/sample_flows.csv --out data/processed/dublin_with_flows.graphml
```

4) Run tests

```bash
pytest -q
```

Structure

- src/traffic_model/: Python package with CLI and modules
- configs/: YAML configs (e.g., Dublin)
- examples/: Example flows and usage
- data/: Raw and processed data (not versioned; placeholders provided)
- notebooks/: Jupyter notebooks for experiments
- docs/latex/: LaTeX notes/report
- tests/: Unit tests and sanity checks
- .github/workflows/: CI for linting and tests

Notes

- Graph building uses OSMnx; simplification groups small neighbourhoods into supernodes.
- Flows are attached as node attributes; sample CSV provided.
- Visualisation via Folium (interactive HTML) and OSMnx (static plots).


