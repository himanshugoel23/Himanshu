"""Paper broker: simulates futures fills with slippage + costs. No real orders ever."""
from dataclasses import dataclass, field


@dataclass
class Position:
    qty: int = 0            # signed: +long / -short (in contracts)
    avg: float = 0.0
    stop: float | None = None


@dataclass
class PaperBroker:
    lot_size: int = 75            # e.g. NIFTY lot; check current exchange spec
    cash: float = 1_000_000.0
    slippage_bps: float = 1.0
    fee_per_order: float = 40.0   # approx brokerage+taxes; tune to your broker
    pos: Position = field(default_factory=Position)
    realized: float = 0.0
    trades: list = field(default_factory=list)

    def equity(self, price: float) -> float:
        return self.cash + self.realized + self.pos.qty * self.lot_size * (price - self.pos.avg)

    def _fill(self, side: int, qty: int, price: float, ts) -> float:
        px = price * (1 + side * self.slippage_bps / 1e4)
        q = side * qty
        if self.pos.qty and (self.pos.qty > 0) != (q > 0):          # reducing / closing
            closed = min(abs(q), abs(self.pos.qty))
            self.realized += closed * self.lot_size * (px - self.pos.avg) * (1 if self.pos.qty > 0 else -1)
        new = self.pos.qty + q
        if new == 0:
            self.pos = Position()
        elif self.pos.qty == 0 or (self.pos.qty > 0) != (new > 0):  # opened from flat, or flipped
            self.pos = Position(qty=new, avg=px)
        elif (self.pos.qty > 0) == (q > 0):                          # adding
            self.pos.avg = (self.pos.avg * abs(self.pos.qty) + px * abs(q)) / abs(new)
            self.pos.qty = new
        else:                                                        # partial reduce
            self.pos.qty = new
        self.realized -= self.fee_per_order
        self.trades.append((str(ts), "BUY" if side > 0 else "SELL", qty, round(px, 2)))
        return px

    def order(self, side: str, lots: int, price: float, ts, stop: float | None = None) -> float:
        px = self._fill(1 if side == "BUY" else -1, lots, price, ts)
        if self.pos.qty: self.pos.stop = stop if stop is not None else self.pos.stop
        return px

    def check_stop(self, bar, ts) -> bool:
        """Call each bar with high/low: stop-outs are executed by the system, not the LLM."""
        p = self.pos
        if p.qty and p.stop is not None:
            hit = (p.qty > 0 and bar.low <= p.stop) or (p.qty < 0 and bar.high >= p.stop)
            if hit:
                self._fill(-1 if p.qty > 0 else 1, abs(p.qty), p.stop, ts)
                return True
        return False
