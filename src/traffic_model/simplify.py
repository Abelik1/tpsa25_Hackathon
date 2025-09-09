"""Graph simplification into supernodes (placeholder)."""

import networkx as nx
from .neighborhood_detect import detect_neighborhoods


def simplify_graph(G: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Collapse detected neighborhoods into supernodes.

    Placeholder: currently returns the input graph unchanged. This function is
    designed so the team can implement a real contraction: build a mapping from
    node->supernode, contract nodes, and reweight edges.
    """
    _ = detect_neighborhoods(G)
    return G


