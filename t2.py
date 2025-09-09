import argparse
import math
import osmnx as ox
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation


def load_graph(place_name: str = "Dublin, Ireland", network_type: str = "drive"):
    """Load a drivable street network for the given place."""
    return ox.graph_from_place(place_name, network_type=network_type)


def ensure_travel_time_weights(G):
    """Add edge speeds and travel times if not present to support fastest-path routing."""
    # OSMnx helpers add 'speed_kph' and 'travel_time' (seconds)
    if not all("speed_kph" in d for u, v, k, d in G.edges(keys=True, data=True)):
        G = ox.add_edge_speeds(G)
    if not all("travel_time" in d for u, v, k, d in G.edges(keys=True, data=True)):
        G = ox.add_edge_travel_times(G)
    return G


def nearest_node_from_latlon(G, lat: float, lon: float):
    """Return nearest node id to given latitude and longitude.

    Note: osmnx.nearest_nodes expects (x=lon, y=lat).
    """
    return ox.distance.nearest_nodes(G, lon, lat)


def compute_route(G, orig_lat: float, orig_lon: float, dest_lat: float, dest_lon: float, fastest: bool):
    """Compute a route between origin and destination using length or travel_time."""
    orig = nearest_node_from_latlon(G, orig_lat, orig_lon)
    dest = nearest_node_from_latlon(G, dest_lat, dest_lon)
    weight = "travel_time" if fastest else "length"
    try:
        return nx.shortest_path(G, orig, dest, weight=weight)
    except nx.NetworkXNoPath:
        print(f"No path found between {orig} and {dest}.")
        return None


def get_route_xy(G, route_nodes):
    """Return lists of x (lon) and y (lat) coordinates for the route nodes."""
    node_positions = {node: (data["x"], data["y"]) for node, data in G.nodes(data=True)}
    coords = [node_positions[n] for n in route_nodes]
    x, y = zip(*coords)
    return list(x), list(y)


def interpolate_route(x_lon, y_lat, target_speed_mps: float, frame_interval_ms: int = 50):
    """Interpolate a smooth path along the route at approximately constant speed.

    We project lon/lat to a metric CRS (via OSMnx) to compute distances in meters,
    then interpolate positions in lon/lat proportional to progress along each segment.
    """
    # Build a temporary LineString-like set of points and compute segment lengths in meters
    # Create a minimal graph-like structure for projection: use points as nodes
    # Simpler approach: approximate geodesic distance segment-wise using ox.distance.great_circle_vec
    segment_lengths_m = []
    for i in range(len(x_lon) - 1):
        seg_len = ox.distance.great_circle_vec(y_lat[i], x_lon[i], y_lat[i + 1], x_lon[i + 1])
        segment_lengths_m.append(seg_len)

    total_length_m = sum(segment_lengths_m)
    if total_length_m == 0:
        return x_lon, y_lat

    # Determine number of frames based on speed and interval
    frame_dt_s = frame_interval_ms / 100.0 / 10.0  # keep numeric stable (== frame_interval_ms / 1000)
    frame_dt_s = frame_interval_ms / 1000.0
    total_time_s = total_length_m / max(target_speed_mps, 0.1)
    num_frames = max(int(math.ceil(total_time_s / frame_dt_s)), 2)

    # Interpolate positions
    # Build cumulative distances along the route
    cumulative = [0.0]
    for seg in segment_lengths_m:
        cumulative.append(cumulative[-1] + seg)

    xs, ys = [], []
    for f in range(num_frames):
        d = (f / (num_frames - 1)) * total_length_m
        # find segment containing distance d
        # linear search is fine for short routes
        j = 0
        while j < len(segment_lengths_m) and cumulative[j + 1] < d:
            j += 1
        # handle last point
        if j >= len(segment_lengths_m):
            xs.append(x_lon[-1])
            ys.append(y_lat[-1])
            continue
        seg_len = max(segment_lengths_m[j], 1e-6)
        t = (d - cumulative[j]) / seg_len
        # interpolate lon/lat on this segment
        x = x_lon[j] + t * (x_lon[j + 1] - x_lon[j])
        y = y_lat[j] + t * (y_lat[j + 1] - y_lat[j])
        xs.append(x)
        ys.append(y)
    return xs, ys


def animate_route(G, route_nodes, speed_mps: float = 10.0, frame_interval_ms: int = 50, save_path: str = None, fps: int = 20):
    """Plot the graph, draw the route, and animate a marker moving along it.

    If save_path is provided, the animation will be saved (GIF/MP4 based on extension).
    """
    fig, ax = ox.plot_graph(G, show=False, close=False)

    # route line
    x_nodes, y_nodes = get_route_xy(G, route_nodes)
    ax.plot(x_nodes, y_nodes, c="red", lw=3, alpha=0.7)

    # interpolated positions for smooth animation
    x_smooth, y_smooth = interpolate_route(x_nodes, y_nodes, speed_mps, frame_interval_ms)

    (car,) = ax.plot([], [], "bo", markersize=10)

    def update(frame_idx):
        car.set_data([x_smooth[frame_idx]], [y_smooth[frame_idx]])
        return car,

    ani = FuncAnimation(
        fig,
        update,
        frames=len(x_smooth),
        interval=frame_interval_ms,
        blit=True,
        repeat=False,
    )

    if save_path:
        ext = (save_path.split(".")[-1] or "").lower()
        if ext in {"gif"}:
            ani.save(save_path, writer="pillow", fps=fps)
        elif ext in {"mp4", "m4v"}:
            ani.save(save_path, writer="ffmpeg", fps=fps)
        else:
            # default to mp4 if unknown extension
            ani.save(save_path + ".mp4", writer="ffmpeg", fps=fps)
    else:
        plt.show()


def parse_args():
    parser = argparse.ArgumentParser(description="Route animation on OSMnx graph")
    parser.add_argument("--place", type=str, default="Dublin, Ireland", help="Place name to download graph for")
    parser.add_argument("--origin", type=str, default="53.3438,-6.2546", help="Origin as 'lat,lon'")
    parser.add_argument("--dest", type=str, default="53.4273,-6.2700", help="Destination as 'lat,lon'")
    parser.add_argument("--fastest", action="store_true", help="Use fastest path by travel_time instead of shortest")
    parser.add_argument("--speed", type=float, default=10.0, help="Animation speed in m/s")
    parser.add_argument("--interval", type=int, default=50, help="Frame interval in ms")
    parser.add_argument("--save", type=str, default=None, help="Output path to save animation (gif/mp4)")
    parser.add_argument("--fps", type=int, default=20, help="FPS when saving animation")
    return parser.parse_args()


def parse_latlon(value: str):
    parts = value.split(",")
    if len(parts) != 2:
        raise ValueError("Coordinates must be in 'lat,lon' format")
    lat = float(parts[0].strip())
    lon = float(parts[1].strip())
    return lat, lon


def main():
    args = parse_args()

    G = load_graph(args.place, network_type="drive")
    G = ensure_travel_time_weights(G)

    orig_lat, orig_lon = parse_latlon(args.origin)
    dest_lat, dest_lon = parse_latlon(args.dest)

    route_nodes = compute_route(G, orig_lat, orig_lon, dest_lat, dest_lon, fastest=args.fastest)

    if route_nodes is not None:
        animate_route(
            G,
            route_nodes,
            speed_mps=args.speed,
            frame_interval_ms=args.interval,
            save_path=args.save,
            fps=args.fps,
        )


if __name__ == "__main__":
    main()