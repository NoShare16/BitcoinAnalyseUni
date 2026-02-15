from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional, Union, Literal

import pandas as pd
import requests


def _to_ms(ts: Union[str, datetime, int, float]) -> int:
    """Convert datetime / ISO string / unix seconds / unix ms -> unix ms."""
    if isinstance(ts, datetime):
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return int(ts.timestamp() * 1000)

    if isinstance(ts, str):
        dt = pd.to_datetime(ts, utc=True)
        return int(dt.timestamp() * 1000)

    ts = float(ts)
    # assume seconds if small, else ms
    return int(ts * 1000) if ts < 10_000_000_000 else int(ts)


def fetch_binance_ohlcv(
    symbol: str = "BTCUSDT",
    interval: str = "1d",
    start: Union[str, datetime, int, float] = "2017-01-01",
    end: Optional[Union[str, datetime, int, float]] = None,
    limit: int = 1000,
    base_url: str = "https://api.binance.com",
    pause_s: float = 0.2,
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """
    Fetch historical OHLCV klines from Binance Spot REST API (/api/v3/klines).

    Returns a DataFrame indexed by UTC open_time with columns:
    open, high, low, close, volume, close_time, quote_asset_volume, num_trades,
    taker_buy_base_volume, taker_buy_quote_volume

    Binance endpoint docs: /api/v3/klines (max limit=1000 per request).
    """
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

        last_open_time = data[-1][0]      # ms
        next_start = last_open_time + 1   # avoid duplicates

        if len(data) < limit:
            break
        if end_ms is not None and last_open_time >= end_ms:
            break

        time.sleep(pause_s)

    if not rows:
        return pd.DataFrame()

    cols = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_asset_volume", "num_trades",
        "taker_buy_base_volume", "taker_buy_quote_volume", "ignore"
    ]
    df = pd.DataFrame(rows, columns=cols)

    # Convert types
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)

    num_cols = ["open", "high", "low", "close", "volume",
                "quote_asset_volume", "taker_buy_base_volume", "taker_buy_quote_volume"]
    df[num_cols] = df[num_cols].astype(float)
    df["num_trades"] = df["num_trades"].astype(int)

    # Use open_time as index
    df = df.sort_values("open_time").set_index("open_time")

    # Keep only meaningful columns
    df = df.drop(columns=["ignore"], errors="ignore")

    # Remove any duplicate index entries just in case
    df = df[~df.index.duplicated(keep="first")]

    return df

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
    """
    Fetch Binance Spot klines (/api/v3/klines) and return them *raw* as a DataFrame.

    - No type conversion
    - No datetime parsing
    - No index setting
    - Keeps the 'ignore' column
    """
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
    """
    Fetch Fear & Greed Index data from alternative.me API and return as a DataFrame.

    Parameters
    ----------
    limit : int
        Number of results to return. Default 0 returns all available data.
        Note: 'time_until_update' is only included when limit=1 (latest value).
    fmt : {"json", "csv"}
        Response format requested from API.
    date_format : {"us", "cn", "kr", "world"} or None
        Date format parameter. If None, the API returns unix timestamps (when fmt="json").
    timeout : int
        Request timeout in seconds.

    Returns
    -------
    pd.DataFrame
        Columns (when fmt="json"): value (int), value_classification (str),
        timestamp (int), date_utc (datetime64[ns, UTC]), time_until_update (float, optional)
        Sorted by date_utc ascending.
    """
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

        # Try to normalize column names (API usually returns: value, value_classification, timestamp)
        # If timestamp is a formatted date in CSV mode, we try to parse it.
        if "timestamp" in df.columns:
            # Could be unix OR formatted date depending on API behavior; try numeric first.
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
