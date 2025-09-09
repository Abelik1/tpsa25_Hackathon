"""Attach time-series flows to nodes or supernodes (placeholder)."""

from pathlib import Path
import pandas as pd
import networkx as nx


def attach_flows(G: nx.MultiDiGraph, csv_path: Path) -> nx.MultiDiGraph:
    """Attach flows from CSV to nodes as an attribute 'flow_ts'.

    Expected CSV columns: node_id, t0, t1, ... (wide format). Any missing nodes
    are ignored; any missing timestamps are allowed (NaN).
    """
    df = pd.read_csv(csv_path)
    if "node_id" not in df.columns:
        raise ValueError("CSV must contain column 'node_id'")
    flow_cols = [c for c in df.columns if c != "node_id"]
    flows = {
        int(row["node_id"]): {"timestamps": flow_cols, "values": [row[c] for c in flow_cols]}
        for _, row in df.iterrows()
    }
    for n in G.nodes:
        if n in flows:
            G.nodes[n]["flow_ts"] = flows[n]
    return G


