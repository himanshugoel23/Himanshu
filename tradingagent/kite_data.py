"""Zerodha Kite Connect -> CSV for run_paper.py. READ-ONLY: this module never places orders.

Setup (needs a Kite Connect developer app + historical-data subscription):
  export KITE_API_KEY=...  KITE_API_SECRET=...
  python kite_data.py login                      # prints login URL; log in, copy request_token from redirect URL
  python kite_data.py token <request_token>      # prints access token (valid until ~6am next day)
  export KITE_ACCESS_TOKEN=...
  python kite_data.py fetch --symbol NIFTY --days 60 --out nifty_5m.csv
  python run_paper.py --csv nifty_5m.csv --every 5
"""
import argparse, os, datetime as dt
import pandas as pd
from kiteconnect import KiteConnect


def client(need_token=True) -> KiteConnect:
    k = KiteConnect(api_key=os.environ["KITE_API_KEY"])
    if need_token: k.set_access_token(os.environ["KITE_ACCESS_TOKEN"])
    return k


def nearest_future(k: KiteConnect, name: str) -> dict:
    today = dt.date.today()
    futs = [i for i in k.instruments("NFO")
            if i["name"] == name and i["instrument_type"] == "FUT" and i["expiry"] >= today]
    if not futs: raise SystemExit(f"no futures found for {name}")
    return min(futs, key=lambda i: i["expiry"])


def fetch(k, name, days, interval="5minute") -> pd.DataFrame:
    inst = nearest_future(k, name)
    print(f"using {inst['tradingsymbol']} (lot {inst['lot_size']}, expiry {inst['expiry']})")
    end, frames = dt.datetime.now(), []
    start = end - dt.timedelta(days=days)
    while start < end:                       # Kite caps 5-min requests at 100 days; chunk at 60
        chunk_end = min(start + dt.timedelta(days=60), end)
        rows = k.historical_data(inst["instrument_token"], start, chunk_end, interval, continuous=False, oi=True)
        frames.append(pd.DataFrame(rows)); start = chunk_end
    df = pd.concat(frames).drop_duplicates("date").rename(columns={"date": "timestamp"})
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None)
    return df.set_index("timestamp").sort_index()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login")
    t = sub.add_parser("token"); t.add_argument("request_token")
    f = sub.add_parser("fetch"); f.add_argument("--symbol", default="NIFTY")
    f.add_argument("--days", type=int, default=60); f.add_argument("--out", default="nifty_5m.csv")
    a = ap.parse_args()
    if a.cmd == "login": print(client(False).login_url())
    elif a.cmd == "token":
        print(client(False).generate_session(a.request_token, api_secret=os.environ["KITE_API_SECRET"])["access_token"])
    else:
        df = fetch(client(), a.symbol, a.days); df.to_csv(a.out); print(f"wrote {len(df)} bars -> {a.out}")
