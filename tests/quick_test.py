from traffic_model import (
  load_graph_from_csv, generate_synthetic_flows,
  detect_and_collapse, save_folium_flow_map
)
from traffic_model import get_scats_download_links, download_scats_zip, read_scats_zip

# Discover links
pages = [
  "https://data.smartdublin.ie/datasets/traffic/SCATS/Volumes",
  "https://data.smartdublin.ie/datasets/traffic/SCATS",
]
links = get_scats_download_links(pages )
print("Found:", links[:5])

# Download January 2024 by scraping/selection
zip_path = download_scats_zip("January", 2024)
df = read_scats_zip(zip_path)
# 1) Load graph (also writes edges_with_capacity.csv)
G = load_graph_from_csv("node_data.csv", "edges_data.csv", edges_out_csv="edges_with_capacity.csv")

# 2) Generate synthetic 24-point hourly flows on edges
generate_synthetic_flows(G)

# 3) Detect neighborhoods (single-bridge) and collapse to supernodes
Gc, neighborhoods = detect_and_collapse(G)
print(f"Collapsed {len(neighborhoods)} neighborhoods.")

# 4) Save interactive map (HTML)
save_folium_flow_map(Gc, "flow_map.html")
print("Wrote flow_map.html")