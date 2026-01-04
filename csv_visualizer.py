"""Simple CSV visualizer for iPhone prices.

Reads a CSV (default: prices.csv), shows the DataFrame and creates a bar chart
showing the latest price per store. Usage:

    python csv_visualizer.py --csv prices.csv --out chart.png

Requires: pandas, matplotlib
Install with: pip install pandas matplotlib
"""
from __future__ import annotations

import argparse
from datetime import datetime
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd


DATE_FORMAT = "%d-%m-%Y"  # matches the date format in prices.csv


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    # ensure expected columns exist
    expected = {"store", "price", "date", "raw"}
    if not expected.issubset(set(df.columns)):
        raise ValueError(f"CSV missing expected columns. Found: {list(df.columns)}")

    # parse date column
    df["date_parsed"] = pd.to_datetime(df["date"], format=DATE_FORMAT, errors="coerce")

    # price may be empty string; convert to numeric
    df["price_num"] = pd.to_numeric(df["price"].replace("", None), errors="coerce")

    return df


def latest_price_per_store(df: pd.DataFrame) -> pd.DataFrame:
    # keep only rows with a parsed date; if none use the last occurrence
    df = df.sort_values(["store", "date_parsed"], ascending=[True, True])
    idx = df.groupby("store")["date_parsed"].idxmax().dropna()
    latest = df.loc[idx].copy()
    latest = latest.sort_values("price_num", ascending=False)
    return latest


def plot_prices(df: pd.DataFrame, out: Optional[str] = None) -> None:
    stores = df["store"]
    prices = df["price_num"].fillna(0)

    plt.figure(figsize=(10, 6))
    bars = plt.bar(stores, prices, color="#2a9d8f")
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Price (EUR)")
    plt.title("Latest iPhone price per store")
    plt.tight_layout()

    # annotate bars with price values
    for bar, val in zip(bars, prices):
        if val and not pd.isna(val):
            plt.text(bar.get_x() + bar.get_width() / 2, val, f"{val:.0f}€", ha="center", va="bottom")

    if out:
        plt.savefig(out)
        print(f"Chart saved to {out}")
    else:
        plt.show()


def plot_timeseries(df: pd.DataFrame, out: Optional[str] = None) -> None:
    """Plot price history (time-series) for each store."""
    # pivot so each store is a column, index is date
    ts = df.dropna(subset=["date_parsed"]).copy()
    pivot = ts.pivot_table(index="date_parsed", columns="store", values="price_num")

    plt.figure(figsize=(12, 6))
    pivot.plot(marker="o", linewidth=2)
    plt.ylabel("Price (EUR)")
    plt.title("iPhone price history by store")
    plt.legend(title="Store", bbox_to_anchor=(1.05, 1), loc="upper left")
    plt.tight_layout()

    if out:
        plt.savefig(out)
        print(f"Time-series chart saved to {out}")
    else:
        plt.show()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="prices.csv", help="Path to CSV file")
    parser.add_argument("--out", default=None, help="Path to save chart (PNG). If omitted, show interactively.")
    parser.add_argument("--timeseries", action="store_true", help="Also generate a time-series chart of price history")
    args = parser.parse_args()

    df = load_data(args.csv)
    print("CSV head:\n", df.head().to_string(index=False))

    latest = latest_price_per_store(df)
    print("\nLatest price per store:\n", latest[["store", "price", "date"]].to_string(index=False))

    plot_prices(latest, args.out)

    if args.timeseries:
        plot_timeseries(df, out=(args.out.replace('.png', '_timeseries.png') if args.out else None))


if __name__ == "__main__":
    main()
