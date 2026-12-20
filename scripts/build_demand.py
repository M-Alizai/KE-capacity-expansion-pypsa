"""
Build a synthetic hourly demand profile for Karachi (2025) from public
NASA POWER weather data.

The profile is ILLUSTRATIVE: built from temperature, humidity, hour of day
and day of week, then scaled to a round peak of 3,800 MW. It does not
reproduce K-Electric's measured demand.

Usage:
    python scripts/build_demand.py            # download weather + build demand
    python scripts/build_demand.py --offline  # rebuild from data/weather/karachi_2025.csv
"""

import argparse
import json
import pathlib
import urllib.request

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEATHER = ROOT / "data" / "weather" / "karachi_2025.csv"
OUTPUT = ROOT / "data" / "demand_2025_synthetic.csv"
PEAK_MW = 3_800

URL = (
    "https://power.larc.nasa.gov/api/temporal/hourly/point"
    "?parameters=T2M,RH2M&community=RE&latitude=24.86&longitude=67.01"
    "&start=20250101&end=20251231&format=JSON&time-standard=LST"
)


def download():
    with urllib.request.urlopen(URL, timeout=120) as response:
        params = json.load(response)["properties"]["parameter"]
    df = pd.DataFrame(params)
    df.index = pd.to_datetime(df.index, format="%Y%m%d%H")
    df.index.name = "snapshot"
    df = df.replace(-999.0, np.nan).interpolate(limit_direction="both")
    WEATHER.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(WEATHER)
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    w = pd.read_csv(WEATHER, index_col=0, parse_dates=True) if args.offline else download()

    # Humid heat drives air-conditioning load in Karachi; buildings respond with a lag
    heat = w["T2M"] + 0.05 * (w["RH2M"] - 50).clip(lower=0)
    felt = heat.rolling(6, min_periods=1).mean().shift(3).bfill()

    hour_shape = np.array([
        0.90, 0.87, 0.84, 0.82, 0.80, 0.79, 0.80, 0.83,
        0.87, 0.90, 0.92, 0.93, 0.93, 0.93, 0.93, 0.94,
        0.95, 0.96, 0.98, 1.00, 1.00, 0.99, 0.97, 0.94,
    ])
    idx = w.index
    cooling = 0.045 * np.clip(felt - 21, 0, None)
    weekday = np.where(idx.dayofweek == 6, 0.92, np.where(idx.dayofweek == 4, 0.97, 1.0))

    load = pd.Series(hour_shape[idx.hour] * (1 + cooling) * weekday, index=idx)
    load = load.rolling(3, center=True, min_periods=1).mean()
    load = (load / load.max() * PEAK_MW).round(2).rename("Load")
    load.to_csv(OUTPUT)
    print(load.describe().round(1))
    print(f"Annual demand: {load.sum() / 1e6:.2f} TWh")


if __name__ == "__main__":
    main()
