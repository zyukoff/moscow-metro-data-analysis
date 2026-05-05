"""
Generate summary tables and figures for the Moscow metro network analysis.

Run from repository root:
    python src/analyze_metro.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"
TABLES = ROOT / "reports" / "tables"


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    station_metrics = pd.read_csv(PROCESSED / "station_metrics.csv")
    line_metrics = pd.read_csv(PROCESSED / "line_metrics.csv")

    station_metrics.sort_values("betweenness", ascending=False).head(15).to_csv(
        TABLES / "top_15_stations_by_centrality.csv", index=False
    )
    line_metrics.sort_values("stations_count", ascending=False).to_csv(TABLES / "line_summary.csv", index=False)

    plt.figure(figsize=(10, 7))
    plt.scatter(
        station_metrics["lng"],
        station_metrics["lat"],
        s=station_metrics["betweenness"] * 12000 + 8,
        alpha=0.65,
    )
    plt.title("Станции московского метро: размер точки = сетевая важность")
    plt.xlabel("Долгота")
    plt.ylabel("Широта")
    plt.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(FIGURES / "01_station_importance_map.png", dpi=180)
    plt.close()

    top = station_metrics.sort_values("betweenness", ascending=False).head(15).sort_values("betweenness")
    plt.figure(figsize=(9, 6))
    plt.barh(top["name"] + " / " + top["line_name"], top["betweenness"])
    plt.title("Топ-15 станций по betweenness centrality")
    plt.xlabel("Betweenness centrality")
    plt.tight_layout()
    plt.savefig(FIGURES / "02_top_transfer_nodes.png", dpi=180)
    plt.close()

    lines_sorted = line_metrics.sort_values("stations_count", ascending=True)
    plt.figure(figsize=(9, 7))
    plt.barh(lines_sorted["line_name"], lines_sorted["stations_count"])
    plt.title("Количество станций по линиям")
    plt.xlabel("Количество станций")
    plt.tight_layout()
    plt.savefig(FIGURES / "03_stations_by_line.png", dpi=180)
    plt.close()

    plt.figure(figsize=(8, 6))
    plt.scatter(station_metrics["distance_to_center_km"], station_metrics["betweenness"], alpha=0.6)
    plt.title("Связь удалённости от центра и сетевой важности станции")
    plt.xlabel("Расстояние до центра, км")
    plt.ylabel("Betweenness centrality")
    plt.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(FIGURES / "04_center_distance_vs_importance.png", dpi=180)
    plt.close()


if __name__ == "__main__":
    main()
