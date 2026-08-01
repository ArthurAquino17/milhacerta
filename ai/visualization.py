import io
import base64
import json
import csv
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
from typing import Any

def generate_cpm_chart(series: list[dict[str, Any]], program_name: str, route: str) -> bytes:
    """Generate a PNG chart of CPM over time."""
    df = pd.DataFrame(series)
    df["observed_on"] = pd.to_datetime(df["observed_on"])
    df = df.sort_values("observed_on")
    
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["observed_on"], df["cpm"], marker="o", linestyle="-", color="#2c3e50")
    ax.set_title(f"{program_name} – {route}")
    ax.set_xlabel("Date")
    ax.set_ylabel("CPM (cents per mile)")
    ax.grid(True, linestyle="--", alpha=0.5)
    
    # Save to buffer
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150)
    plt.close()
    return buf.getvalue()

def export_to_json(result: dict[str, Any], path: Path) -> None:
    """Export full analysis to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

def export_to_csv(result: dict[str, Any], path: Path) -> None:
    """Export ranking to CSV."""
    ranking = result.get("ranking", [])
    fieldnames = ["rank", "program", "company", "latest_cpm", "avg_cpm", "trend"]
    
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for r in ranking:
            writer.writerow({
                "rank": r["rank"],
                "program": r["program_name"],
                "company": r["company"],
                "latest_cpm": r["latest_cpm"],
                "avg_cpm": r["avg_cpm"],
                "trend": r["trend_direction"]
            })