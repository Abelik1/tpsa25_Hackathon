# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Overview

This is a route animation tool built for the TPSA25 Hackathon that visualizes pathfinding on real-world street networks. The project uses OSMnx to download OpenStreetMap data, NetworkX for graph algorithms, and Matplotlib for animated visualizations. The main script `t2.py` creates smooth animated routes between two geographic points, showing either shortest or fastest paths.

## Common Commands

### Running the Route Animation
```bash
# Basic usage with default Dublin coordinates
python t2.py

# Custom location and coordinates
python t2.py --place "San Francisco, USA" --origin "37.7749,-122.4194" --dest "37.7849,-122.4094"

# Generate fastest route (by travel time) instead of shortest
python t2.py --fastest

# Save animation as GIF or MP4
python t2.py --save route_animation.gif
python t2.py --save route_animation.mp4 --fps 30

# Adjust animation speed and frame timing
python t2.py --speed 15.0 --interval 30
```

### Testing and Development
```bash
# Check script help and options
python t2.py --help

# Test dependencies are available
python -c "import osmnx, networkx, matplotlib; print('All dependencies available')"

# Check Python version
python --version
```

### Environment Setup
```bash
# Activate the virtual environment
# On Windows (PowerShell)
venv\Scripts\Activate.ps1
# On Windows (Command Prompt)
venv\Scripts\activate.bat
# On macOS/Linux
source venv/bin/activate

# Install dependencies from requirements.txt
pip install -r requirements.txt

# Deactivate virtual environment when done
deactivate
```

### Package Management
```bash
# Create new virtual environment (if needed)
python -m venv venv

# Install individual packages (if not using requirements.txt)
pip install osmnx networkx matplotlib pillow

# Generate requirements.txt from current environment
pip freeze > requirements.txt

# Note: ffmpeg needs to be installed separately for MP4 output
```

## Architecture and Code Structure

### Core Components

**Graph Loading & Processing (`load_graph`, `ensure_travel_time_weights`)**
- Downloads street network data from OpenStreetMap using OSMnx
- Adds speed and travel time attributes to graph edges for routing calculations
- Supports different network types (drive, walk, bike)

**Routing Engine (`compute_route`, `nearest_node_from_latlon`)**
- Converts lat/lon coordinates to graph nodes using spatial indexing
- Implements shortest path algorithms with configurable weights (distance vs time)
- Uses NetworkX's Dijkstra implementation for optimal pathfinding

**Animation System (`animate_route`, `interpolate_route`)**
- Interpolates smooth movement along route segments using geodesic distance calculations
- Creates time-based animation frames with configurable speed and intervals
- Handles coordinate transformations between geographic and screen space

**Visualization Layer (matplotlib integration)**
- Uses OSMnx's built-in plotting functions for base map rendering
- Overlays route paths and animated markers
- Supports export to multiple formats (GIF, MP4) with codec selection

### Key Technical Details

- **Coordinate System**: Uses WGS84 lat/lon coordinates, converts internally for distance calculations
- **Distance Calculations**: Uses `ox.distance.great_circle_vec` for accurate geodesic distances
- **Graph Weights**: Supports both "length" (meters) and "travel_time" (seconds) for routing
- **Animation Interpolation**: Linear interpolation in geographic space with constant velocity targeting
- **Memory Management**: Loads entire graph into memory; suitable for city-scale networks

### Default Configuration
- **Place**: Dublin, Ireland
- **Origin**: Trinity College area (53.3438, -6.2546)
- **Destination**: Phoenix Park area (53.4273, -6.2700)
- **Speed**: 10 m/s animation speed
- **Frame Rate**: 50ms intervals (20 FPS equivalent)

### Dependencies Architecture
- **OSMnx**: Primary interface for OpenStreetMap data and network analysis
- **NetworkX**: Graph data structure and shortest path algorithms
- **Matplotlib**: Visualization and animation framework
- **argparse**: Command-line interface (standard library)
- **math**: Mathematical utilities (standard library)

The codebase follows a functional programming approach with clear separation between data loading, computation, and visualization phases.
