"""Market data. Start with CSV/synthetic; swap in Kite/Angel/Upstox historical API later.

CSV columns: timestamp,open,high,low,close,volume
"""
import numpy as np
import pandas as pd


def load_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp")


def synthetic(n: int = 600, start: float = 24000.0, seed: int = 7) -> pd.DataFrame:
    """Random-walk 5-min bars (NIFTY-like) so the pipeline runs with no data/API."""
    rng = np.random.default_rng(seed)
    close = start * np.exp(np.cumsum(rng.normal(0, 0.0012, n)))
    open_ = np.r_[start, close[:-1]]
    high = np.maximum(open_, close) * (1 + rng.uniform(0, 0.0006, n))
    low = np.minimum(open_, close) * (1 - rng.uniform(0, 0.0006, n))
    idx = pd.date_range("2026-01-01 09:15", periods=n, freq="5min")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close,
                         "volume": rng.integers(1_000, 50_000, n)}, index=idx)


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["ema9"] = d.close.ewm(span=9).mean()
    d["ema21"] = d.close.ewm(span=21).mean()
    delta = d.close.diff()
    up, down = delta.clip(lower=0).rolling(14).mean(), (-delta.clip(upper=0)).rolling(14).mean()
    d["rsi14"] = 100 - 100 / (1 + up / down.replace(0, np.nan))
    tr = pd.concat([d.high - d.low, (d.high - d.close.shift()).abs(),
                    (d.low - d.close.shift()).abs()], axis=1).max(axis=1)
    d["atr14"] = tr.rolling(14).mean()
    return d


def add_levels(df: pd.DataFrame) -> pd.DataFrame:
    """VWAP (per day), ORB high/low (first 15 min), prior-day CPR. Needs a DatetimeIndex."""
    d = df.copy()
    day = d.index.date
    tp = (d.high + d.low + d.close) / 3
    d["vwap"] = (tp * d.volume).groupby(day).cumsum() / d.volume.groupby(day).cumsum()
    first = d.groupby(day).head(3)  # 3 x 5-min bars
    d["orb_high"] = first.groupby(first.index.date).high.max().reindex(day).values
    d["orb_low"] = first.groupby(first.index.date).low.min().reindex(day).values
    daily = d.groupby(day).agg(h=("high", "max"), l=("low", "min"), c=("close", "last")).shift(1)
    piv = (daily.h + daily.l + daily.c) / 3
    bc = (daily.h + daily.l) / 2
    cpr = pd.DataFrame({"pivot": piv, "bc": bc, "tc": 2 * piv - bc})
    for k in cpr: d["cpr_" + k] = cpr[k].reindex(day).values
    return d
