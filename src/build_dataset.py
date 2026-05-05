"""
Build processed Moscow metro datasets from raw station and line CSV files.

Run from repository root:
    python src/build_dataset.py
"""
from pathlib import Path
import itertools
import math
import sqlite3

import pandas as pd
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
CENTER_LAT, CENTER_LNG = 55.7522, 37.6156


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS-84 points in kilometers."""
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    stations = pd.read_csv(RAW / "moscow_metro_stations.csv", dtype={"station_id": str})
    lines = pd.read_csv(RAW / "moscow_metro_lines.csv")
    return stations, lines


def build_graph(stations: pd.DataFrame) -> tuple[nx.Graph, pd.DataFrame]:
    graph = nx.Graph()

    for row in stations.itertuples(index=False):
        graph.add_node(
            row.station_id,
            name=row.name,
            line_id=row.line_id,
            line_name=row.line_name,
            lat=row.lat,
            lng=row.lng,
        )

    edges = []
    for line_id, group in stations.sort_values(["line_id", "order"]).groupby("line_id"):
        rows = group.sort_values("order").to_dict("records")
        for start, finish in zip(rows, rows[1:]):
            distance = haversine(start["lat"], start["lng"], finish["lat"], finish["lng"])
            graph.add_edge(start["station_id"], finish["station_id"], weight=distance, edge_type="line")
            edges.append(
                {
                    "from_station_id": start["station_id"],
                    "to_station_id": finish["station_id"],
                    "line_id": line_id,
                    "edge_type": "line",
                    "distance_km": round(distance, 3),
                }
            )

    for name, group in stations.groupby("name"):
        if group["line_id"].nunique() > 1:
            rows = group.to_dict("records")
            for start, finish in itertools.combinations(rows, 2):
                if start["line_id"] != finish["line_id"]:
                    distance = max(
                        0.05,
                        min(0.6, haversine(start["lat"], start["lng"], finish["lat"], finish["lng"])),
                    )
                    graph.add_edge(start["station_id"], finish["station_id"], weight=distance, edge_type="transfer")
                    edges.append(
                        {
                            "from_station_id": start["station_id"],
                            "to_station_id": finish["station_id"],
                            "line_id": None,
                            "edge_type": "transfer",
                            "distance_km": round(distance, 3),
                        }
                    )

    return graph, pd.DataFrame(edges)


def main() -> None:
    stations, lines = load_data()
    stations = stations.copy()
    stations["distance_to_center_km"] = stations.apply(
        lambda r: haversine(r["lat"], r["lng"], CENTER_LAT, CENTER_LNG), axis=1
    )
    transfer_counts = stations.groupby("name")["line_id"].nunique().rename("line_count").reset_index()
    stations = stations.merge(transfer_counts, on="name", how="left")
    stations["is_transfer_by_name"] = stations["line_count"] > 1

    graph, edges = build_graph(stations)

    betweenness = nx.betweenness_centrality(graph, weight="weight", normalized=True)
    closeness = nx.closeness_centrality(graph, distance="weight")
    metrics = pd.DataFrame(
        {
            "station_id": list(graph.nodes()),
            "degree": [graph.degree(n) for n in graph.nodes()],
            "betweenness": [betweenness[n] for n in graph.nodes()],
            "closeness": [closeness[n] for n in graph.nodes()],
        }
    )
    station_metrics = stations.merge(metrics, on="station_id", how="left")

    line_metrics = (
        station_metrics.groupby(["line_id", "line_name"], as_index=False)
        .agg(
            stations_count=("station_id", "count"),
            transfer_stations=("is_transfer_by_name", "sum"),
            avg_distance_to_center_km=("distance_to_center_km", "mean"),
            median_betweenness=("betweenness", "median"),
            max_betweenness=("betweenness", "max"),
        )
    )
    line_lengths = edges[edges["edge_type"] == "line"].groupby("line_id")["distance_km"].sum().rename("approx_line_length_km").reset_index()
    line_metrics = line_metrics.merge(line_lengths, on="line_id", how="left")
    line_metrics["transfer_share"] = line_metrics["transfer_stations"] / line_metrics["stations_count"]

    PROCESSED.mkdir(parents=True, exist_ok=True)
    edges.to_csv(PROCESSED / "metro_edges.csv", index=False)
    station_metrics.round({"distance_to_center_km": 3, "betweenness": 5, "closeness": 5}).to_csv(
        PROCESSED / "station_metrics.csv", index=False
    )
    line_metrics.round(3).to_csv(PROCESSED / "line_metrics.csv", index=False)

    conn = sqlite3.connect(PROCESSED / "moscow_metro_analysis.sqlite")
    stations.to_sql("stations", conn, if_exists="replace", index=False)
    lines.to_sql("lines", conn, if_exists="replace", index=False)
    edges.to_sql("edges", conn, if_exists="replace", index=False)
    station_metrics.round({"distance_to_center_km": 3, "betweenness": 5, "closeness": 5}).to_sql(
        "station_metrics", conn, if_exists="replace", index=False
    )
    line_metrics.round(3).to_sql("line_metrics", conn, if_exists="replace", index=False)
    conn.close()


if __name__ == "__main__":
    main()
