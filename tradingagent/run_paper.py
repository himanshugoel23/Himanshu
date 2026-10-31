"""Backtest / paper-run loop.
  python run_paper.py --bars 300 --every 5          # uses Claude (needs ANTHROPIC_API_KEY)
  python run_paper.py --bars 300 --policy ema        # no API: simple EMA-cross baseline to test plumbing
"""
import argparse, json
from broker import PaperBroker
from risk import RiskLimits, RiskManager
from data import synthetic, load_csv, indicators, add_levels


def ema_policy(broker, risk, df, i):
    r, px = df.iloc[i], df.close.iloc[i]
    want = 1 if r.ema9 > r.ema21 else -1
    cur = (broker.pos.qty > 0) - (broker.pos.qty < 0)
    if want != cur and i > 25:
        if cur: broker.order("SELL" if cur > 0 else "BUY", abs(broker.pos.qty), px, df.index[i])
        side = "BUY" if want > 0 else "SELL"
        stop = px - 2 * r.atr14 if want > 0 else px + 2 * r.atr14
        ok, _ = risk.validate(broker, side, 1, px, stop, broker.equity(px))
        if ok: broker.order(side, 1, px, df.index[i], stop)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv"); ap.add_argument("--bars", type=int, default=300)
    ap.add_argument("--every", type=int, default=5, help="ask the LLM every N bars (cost control)")
    ap.add_argument("--policy", choices=["llm", "ema"], default="llm")
    a = ap.parse_args()
    df = add_levels(indicators(load_csv(a.csv) if a.csv else synthetic(a.bars + 30))).dropna()
    broker = PaperBroker(); risk = RiskManager(RiskLimits(), broker.cash)
    agent = None
    if a.policy == "llm":
        from agent import LLMAgent
        agent = LLMAgent(broker, risk)
    for i in range(len(df)):
        broker.check_stop(df.iloc[i], df.index[i])           # system-enforced stops
        if i % a.every: continue
        agent.step(df, i) if agent else ema_policy(broker, risk, df, i)
    last = df.close.iloc[-1]
    if broker.pos.qty: broker.order("SELL" if broker.pos.qty > 0 else "BUY", abs(broker.pos.qty), last, df.index[-1])
    print(json.dumps({"final_equity": round(broker.equity(last), 2), "trades": len(broker.trades),
                      "net_pnl": round(broker.equity(last) - 1_000_000, 2)}, indent=2))
    if agent: json.dump(agent.log, open("decisions.json", "w"), indent=1)


if __name__ == "__main__":
    main()
