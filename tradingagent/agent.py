"""LLM-driven trading agent: Claude decides via tools; risk.py + broker.py enforce reality."""
import json, pathlib
import anthropic
from risk import RiskManager

MODEL = "claude-sonnet-5-5"

SYSTEM = ("""You are an intraday index-futures trading agent operating in PAPER mode.
Each turn you receive the latest bars/indicators and your position. Decide: hold, enter, adjust or exit.
Rules: always give a stop_loss when entering; prefer no trade over a marginal one; you are
rate-limited by a risk manager that may reject orders - read the rejection and adapt.
Call exactly one of the order tools or `hold`, with a short reason.

PLAYBOOK:
""" + pathlib.Path(__file__).with_name("playbook.md").read_text())

TOOLS = [
    {"name": "place_order", "description": "Market order in lots. BUY/SELL. stop_loss required when opening or adding.",
     "input_schema": {"type": "object", "properties": {
         "side": {"type": "string", "enum": ["BUY", "SELL"]}, "lots": {"type": "integer"},
         "stop_loss": {"type": "number"}, "reason": {"type": "string"}},
         "required": ["side", "lots", "reason"]}},
    {"name": "hold", "description": "Do nothing this bar.",
     "input_schema": {"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"]}},
]


class LLMAgent:
    def __init__(self, broker, risk: RiskManager):
        self.client, self.broker, self.risk = anthropic.Anthropic(), broker, risk
        self.log: list[dict] = []

    def _state(self, df, i):
        recent = df.iloc[max(0, i - 20): i + 1].round(2).reset_index()
        recent["timestamp"] = recent["timestamp"].astype(str)
        p, px = self.broker.pos, df.close.iloc[i]
        return json.dumps({"position": {"lots": p.qty, "avg": round(p.avg, 2), "stop": p.stop},
                           "equity": round(self.broker.equity(px), 2), "last_price": round(px, 2),
                           "bars": recent.to_dict("records")})

    def step(self, df, i):
        ts, px = df.index[i], df.close.iloc[i]
        resp = self.client.messages.create(model=MODEL, max_tokens=500, system=SYSTEM, tools=TOOLS,
                                           tool_choice={"type": "any"},
                                           messages=[{"role": "user", "content": self._state(df, i)}])
        for b in resp.content:
            if b.type != "tool_use": continue
            a = b.input
            if b.name == "hold":
                self.log.append({"ts": str(ts), "action": "hold", "reason": a.get("reason")}); return
            ok, msg = self.risk.validate(self.broker, a["side"], a["lots"], px, a.get("stop_loss"),
                                         self.broker.equity(px))
            if ok:
                fill = self.broker.order(a["side"], a["lots"], px, ts, a.get("stop_loss"))
                self.log.append({"ts": str(ts), "action": a["side"], "lots": a["lots"], "fill": fill,
                                 "stop": a.get("stop_loss"), "reason": a["reason"]})
            else:
                self.log.append({"ts": str(ts), "action": "REJECTED", "why": msg, "reason": a["reason"]})
