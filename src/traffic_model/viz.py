"""Visualisation helpers using Folium and OSMnx (placeholder)."""

from pathlib import Path
import folium
import osmnx as ox
import networkx as nx


def to_folium_map(G: nx.MultiDiGraph) -> folium.Map:
    """Return a simple Folium map with nodes plotted."""
    # Center map using graph's mean coordinates
    xs = [d["x"] for _, d in G.nodes(data=True)]
    ys = [d["y"] for _, d in G.nodes(data=True)]
    center = (sum(ys) / len(ys), sum(xs) / len(xs)) if xs and ys else (0.0, 0.0)
    m = folium.Map(location=center, zoom_start=12, control_scale=True)
    for n, d in G.nodes(data=True):
        folium.CircleMarker(location=(d["y"], d["x"]), radius=2, color="blue", fill=True, fill_opacity=0.6).add_to(m)
    return m


def save_folium_map(m: folium.Map, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(path))


def save_osmnx_plot(G: nx.MultiDiGraph, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ox.plot_graph(G, show=False, save=True, filepath=str(path))


