from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional, Union, Literal

import pandas as pd
import requests


def _to_ms(ts: Union[str, datetime, int, float]) -> int:
    if isinstance(ts, datetime):
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return int(ts.timestamp() * 1000)

    if isinstance(ts, str):
        dt = pd.to_datetime(ts, utc=True)
        return int(dt.timestamp() * 1000)

    ts = float(ts)
    return int(ts * 1000) if ts < 10_000_000_000 else int(ts)


def fetch_binance_klines_raw(
    symbol: str = "BTCUSDT",
    interval: str = "1d",
    start: Union[str, datetime, int, float] = "2017-01-01",
    end: Optional[Union[str, datetime, int, float]] = None,
    limit: int = 1000,
    base_url: str = "https://api.binance.com",
    pause_s: float = 0.2,
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    if not (1 <= limit <= 1000):
        raise ValueError("limit must be between 1 and 1000 (Binance max).")

    start_ms = _to_ms(start)
    end_ms = _to_ms(end) if end is not None else None

    s = session or requests.Session()
    url = f"{base_url.rstrip('/')}/api/v3/klines"

    rows = []
    next_start = start_ms

    while True:
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": next_start,
            "limit": limit,
        }
        if end_ms is not None:
            params["endTime"] = end_ms

        r = s.get(url, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        if not data:
            break

        rows.extend(data)

        last_open_time = data[-1][0]
        next_start = last_open_time + 1

        if len(data) < limit:
            break
        if end_ms is not None and last_open_time >= end_ms:
            break

        time.sleep(pause_s)

    cols = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_asset_volume", "num_trades",
        "taker_buy_base_volume", "taker_buy_quote_volume", "ignore"
    ]
    return pd.DataFrame(rows, columns=cols)


def fetch_fear_greed_index(
    limit: int = 0,
    fmt: Literal["json", "csv"] = "json",
    date_format: Optional[Literal["us", "cn", "kr", "world"]] = None,
    timeout: int = 15,
) -> pd.DataFrame:
    base_url = "https://api.alternative.me/fng/"

    params = {"limit": str(limit), "format": fmt}
    if date_format is not None:
        params["date_format"] = date_format

    resp = requests.get(base_url, params=params, timeout=timeout)
    resp.raise_for_status()

    if fmt == "csv":
        # API returns CSV text; parse with pandas
        from io import StringIO

        csv_text = resp.text
        df = pd.read_csv(StringIO(csv_text))

        #
        if "timestamp" in df.columns:
            ts = pd.to_numeric(df["timestamp"], errors="coerce")
            if ts.notna().all():
                df["date_utc"] = pd.to_datetime(ts.astype("int64"), unit="s", utc=True)
            else:
                df["date_utc"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True, dayfirst=True)
        elif "date" in df.columns:
            df["date_utc"] = pd.to_datetime(df["date"], errors="coerce", utc=True, dayfirst=True)

        if "value" in df.columns:
            df["value"] = pd.to_numeric(df["value"], errors="coerce").astype("Int64")

        # Sort and return
        if "date_utc" in df.columns:
            df = df.sort_values("date_utc").reset_index(drop=True)
        return df

    # JSON mode
    payload = resp.json()

    # API error handling
    api_error = (payload.get("metadata") or {}).get("error")
    if api_error:
        raise RuntimeError(f"API returned error: {api_error}")

    data = payload.get("data", [])
    if not data:
        return pd.DataFrame()

    df = pd.DataFrame(data)

    # Normalize types
    if "value" in df.columns:
        df["value"] = pd.to_numeric(df["value"], errors="coerce").astype("Int64")

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce").astype("Int64")
        df["date_utc"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)

    if "time_until_update" in df.columns:
        df["time_until_update"] = pd.to_numeric(df["time_until_update"], errors="coerce")

    # Sort oldest -> newest (better for merging with BTC time series)
    if "date_utc" in df.columns:
        df = df.sort_values("date_utc").reset_index(drop=True)

    return df
