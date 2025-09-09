"""SCATS traffic volume data fetching and processing utilities.

Functions:
- download_scats_zip(month: str, year: int, dest_dir: Path) -> Path
- read_scats_zip(zip_path: Path) -> pd.DataFrame
- map_sites_to_nodes(df: pd.DataFrame, site_coords: dict[int, tuple[float,float]], G) -> pd.DataFrame
- load_sample_flow() -> pd.DataFrame  # January 2024 convenience
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, Optional, Tuple, List
import io
import zipfile

import pandas as pd
import requests
import networkx as nx
import re
from urllib.parse import urljoin


BASE_URLS = [
    # Note: SmartDublin hosting/naming can change; we try a few sensible bases
    "https://data.smartdublin.ie/datasets/traffic/SCATS/Volumes",
    "https://data.smartdublin.ie/datasets/traffic/SCATS",
]


def _candidate_filenames(month: str, year: int) -> list[str]:
    # Try a variety of month tokens and separators
    month_tokens = [
        month,
        month[:3],
        month.capitalize(),
        month[:3].capitalize(),
        month.upper(),
    ]
    month_tokens = list(dict.fromkeys([m for m in month_tokens if m]))
    patterns = [
        "SCATS_Volumes_{m}{y}.zip",
        "SCATS_Volumes_{m}_{y}.zip",
        "SCATS_Volume_{m}{y}.zip",
        "SCATS_Volume_{m}_{y}.zip",
    ]
    candidates: list[str] = []
    for mt in month_tokens:
        for p in patterns:
            candidates.append(p.format(m=mt, y=year))
    return candidates


def download_scats_zip(month: str, year: int, dest_dir: Path | str = "data/raw", url: str | None = None) -> Path:
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    candidates: list[str]
    if url:
        candidates = [url]
    else:
        filenames = _candidate_filenames(month, year)
        candidates = [f"{base}/{fname}" for base in BASE_URLS for fname in filenames]

        # Scrape listing pages for .zip links and add to candidate URLs
        scraped = get_scats_download_links(BASE_URLS)
        # Prefer links that include year and month tokens
        month_tokens = [month, month[:3], month.capitalize(), month[:3].capitalize(), month.upper()]
        month_tokens = list(dict.fromkeys([m for m in month_tokens if m]))
        preferred = [u for u in scraped if str(year) in u and any(m in u for m in month_tokens)]
        others = [u for u in scraped if u not in preferred]
        candidates = preferred + others + candidates

    last_error: Exception | None = None
    for cand in candidates:
        try:
            r = requests.get(cand, timeout=60)
            if r.status_code == 200 and r.content:
                # Use the last path segment as filename if present
                name = Path(cand).name or f"SCATS_Volumes_{month}{year}.zip"
                out_path = dest_dir / name
                out_path.write_bytes(r.content)
                return out_path
        except Exception as e:
            last_error = e
            continue

    hint = (
        "Could not download SCATS ZIP automatically. Provide a direct URL via 'url=', "
        "or download manually from the SmartDublin portal and pass the local path to read_scats_zip()."
    )
    if last_error:
        raise RuntimeError(hint) from last_error
    raise RuntimeError(hint)


def read_scats_zip(zip_path: Path | str) -> pd.DataFrame:
    """Read the SCATS CSV inside the ZIP and return a tidy DataFrame.

    Output columns: site_id (int), sum_volume (float), avg_volume (float)
    Index: timestamp (datetime) parsed from 'End Time'.
    """
    zip_path = Path(zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        # Assume single CSV inside; otherwise pick the first .csv
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise FileNotFoundError("No CSV found inside ZIP")
        with zf.open(csv_names[0]) as f:
            df = pd.read_csv(f)

    # Standardize column names (strip + lower)
    df.columns = [c.strip() for c in df.columns]
    # Expected columns: 'Site ID', 'End Time', 'Sum volume', 'Avg volume'
    site_col = next((c for c in df.columns if c.lower().replace(" ", "") in {"siteid", "site_id"}), None)
    time_col = next((c for c in df.columns if c.lower().replace(" ", "") in {"endtime", "timestamp"}), None)
    sum_col = next((c for c in df.columns if c.lower().replace(" ", "") in {"sumvolume", "sum_vol", "sum"}), None)
    avg_col = next((c for c in df.columns if c.lower().replace(" ", "") in {"avgvolume", "avg_vol", "avg"}), None)
    if not (site_col and time_col and sum_col and avg_col):
        raise ValueError("CSV missing one of required columns: Site ID, End Time, Sum volume, Avg volume")

    out = pd.DataFrame({
        "site_id": pd.to_numeric(df[site_col], errors="coerce").astype("Int64"),
        "sum_volume": pd.to_numeric(df[sum_col], errors="coerce"),
        "avg_volume": pd.to_numeric(df[avg_col], errors="coerce"),
    })
    ts = pd.to_datetime(df[time_col], errors="coerce", utc=True)
    out.index = ts
    out = out.dropna(subset=["site_id"]).sort_index()
    # ensure site_id int
    out["site_id"] = out["site_id"].astype(int)
    return out


def map_sites_to_nodes(df: pd.DataFrame, site_coords: Dict[int, Tuple[float, float]], G: nx.MultiDiGraph) -> pd.DataFrame:
    """Map SCATS site ids to nearest graph nodes using (lat, lon) coordinates.

    site_coords: dict[site_id] -> (lat, lon)
    Adds a 'node_id' column with the nearest node for each site_id present in df.
    """
    # Prepare node list with coordinates
    nodes = []
    for n, d in G.nodes(data=True):
        x = d.get("x")
        y = d.get("y")
        if x is None or y is None:
            continue
        nodes.append((n, float(y), float(x)))  # (id, lat, lon)
    if not nodes:
        raise ValueError("Graph has no nodes with coordinates 'x' and 'y'")

    # Simple nearest by haversine approximation
    def haversine(lat1, lon1, lat2, lon2):
        from math import radians, sin, cos, asin, sqrt
        R = 6371000.0
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        return 2 * R * asin(sqrt(a))

    site_to_node: Dict[int, int] = {}
    for sid, (slat, slon) in site_coords.items():
        best_node = None
        best_dist = float("inf")
        for n, nlat, nlon in nodes:
            d = haversine(slat, slon, nlat, nlon)
            if d < best_dist:
                best_dist = d
                best_node = n
        if best_node is not None:
            site_to_node[sid] = best_node  # type: ignore[assignment]

    df2 = df.copy()
    df2["node_id"] = df2["site_id"].map(site_to_node)
    return df2


def load_sample_flow(dest_dir: Path | str = "data/raw", url: str | None = None) -> pd.DataFrame:
    """Convenience: download and load January 2024 SCATS volumes as a tidy DataFrame.

    If automatic URL resolution fails on your environment, pass a direct 'url' from the portal,
    or manually download and call read_scats_zip() on the local file.
    """
    zip_path = download_scats_zip("January", 2024, dest_dir=dest_dir, url=url)
    return read_scats_zip(zip_path)


def get_scats_download_links(pages: List[str] | str) -> List[str]:
    """Scrape one or more HTML pages and return absolute URLs to ZIP files.

    Uses a lightweight href regex, avoiding additional HTML parsing dependencies.
    """
    if isinstance(pages, str):
        pages = [pages]
    links: List[str] = []
    href_re = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)
    for base in pages:
        try:
            resp = requests.get(base, timeout=30)
            if resp.status_code != 200:
                continue
            for m in href_re.finditer(resp.text):
                href = m.group(1)
                if href.lower().endswith(".zip") and "SCATS" in href:
                    abs_url = urljoin(base + ("/" if not base.endswith("/") else ""), href)
                    links.append(abs_url)
        except Exception:
            continue
    # de-duplicate preserving order
    seen = set()
    out: List[str] = []
    for u in links:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


__all__ = [
    "download_scats_zip",
    "read_scats_zip",
    "map_sites_to_nodes",
    "load_sample_flow",
    "get_scats_download_links",
]


