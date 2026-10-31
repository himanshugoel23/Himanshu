"""Hard risk limits enforced in code. The LLM can ask; this layer decides."""
from dataclasses import dataclass


@dataclass
class RiskLimits:
    max_lots: int = 2
    max_daily_loss: float = 15_000.0     # INR; trading halts after this
    max_risk_per_trade_pct: float = 0.5  # % of equity risked to stop
    require_stop: bool = True


class RiskManager:
    def __init__(self, limits: RiskLimits, start_equity: float):
        self.l, self.start, self.halted = limits, start_equity, False

    def validate(self, broker, side, lots, price, stop, equity) -> tuple[bool, str]:
        if self.halted: return False, "trading halted (daily loss limit hit)"
        if equity - self.start <= -self.l.max_daily_loss:
            self.halted = True
            return False, "daily loss limit reached; halted"
        if lots <= 0: return False, "lots must be > 0"
        new_qty = broker.pos.qty + (lots if side == "BUY" else -lots)
        reducing = abs(new_qty) < abs(broker.pos.qty)
        if reducing: return True, "ok (reducing)"
        if abs(new_qty) > self.l.max_lots: return False, f"exceeds max_lots={self.l.max_lots}"
        if self.l.require_stop:
            if stop is None: return False, "stop_loss required for new/increased exposure"
            if (side == "BUY" and stop >= price) or (side == "SELL" and stop <= price):
                return False, "stop on wrong side of price"
            risk = abs(price - stop) * broker.lot_size * abs(new_qty)
            if risk > equity * self.l.max_risk_per_trade_pct / 100:
                return False, f"risk {risk:.0f} exceeds {self.l.max_risk_per_trade_pct}% of equity"
        return True, "ok"
