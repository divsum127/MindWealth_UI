"""Fetch external series for the 29 Oct Runic replay (read-only w.r.t. the repo DB).

Writes raw CSVs into ./data/:
  wti_spot_fred.csv   FRED DCOILWTICO (WTI Cushing spot, daily)
  wti_clf_yahoo.csv   Yahoo CL=F front-month futures close (daily)
  spx_yahoo.csv       Yahoo ^GSPC close (daily)
  nfci_fred.csv       FRED NFCI full history (1971+), for full-history percentiles
  cpi_fred.csv        FRED CPIAUCSL (SA index, current vintage) + first-release date (ALFRED output_type=4)
"""
from __future__ import annotations

import io
import os
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
REPO = HERE.parents[3]


def fred_key() -> str | None:
    for line in (REPO / ".env").read_text().splitlines():
        if line.startswith("FRED_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("FRED_API_KEY")


def fred_csv(sid: str) -> pd.DataFrame:
    r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", timeout=60)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = ["date", "value"]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna()


def yahoo(t: str, start: str) -> pd.DataFrame:
    h = yf.Ticker(t).history(start=start, auto_adjust=False)
    s = h["Close"].dropna()
    s.index = s.index.tz_localize(None).normalize()
    return pd.DataFrame({"date": s.index.strftime("%Y-%m-%d"), "value": s.values})


def main() -> None:
    DATA.mkdir(exist_ok=True)
    fred_csv("DCOILWTICO").to_csv(DATA / "wti_spot_fred.csv", index=False)
    yahoo("CL=F", "2000-01-01").to_csv(DATA / "wti_clf_yahoo.csv", index=False)
    yahoo("^GSPC", "1989-01-01").to_csv(DATA / "spx_yahoo.csv", index=False)
    fred_csv("NFCI").to_csv(DATA / "nfci_fred.csv", index=False)
    cpi = fred_csv("CPIAUCSL")
    key = fred_key()
    if key:
        r = requests.get(
            "https://api.stlouisfed.org/fred/series/observations",
            params={"series_id": "CPIAUCSL", "api_key": key, "file_type": "json",
                    "realtime_start": "1776-07-04", "realtime_end": "9999-12-31", "output_type": 4},
            timeout=120,
        )
        r.raise_for_status()
        obs = pd.DataFrame(r.json()["observations"])[["date", "realtime_start", "value"]]
        obs.columns = ["date", "first_release_date", "first_release_level"]
        obs["first_release_level"] = pd.to_numeric(obs["first_release_level"], errors="coerce")
        cpi = cpi.merge(obs, on="date", how="left")
    cpi.to_csv(DATA / "cpi_fred.csv", index=False)
    for f in sorted(DATA.glob("*.csv")):
        d = pd.read_csv(f)
        print(f.name, len(d), d["date"].min(), d["date"].max())


if __name__ == "__main__":
    main()
