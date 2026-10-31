# Trading playbook (NSE index futures, intraday)
Distilled from widely taught, public concepts (Zerodha Varsity modules on technical analysis & futures,
Murphy's *Technical Analysis of the Financial Markets*, Nison's candlestick work, Douglas's *Trading in the Zone*,
Schwager's *Market Wizards*, and common Indian price-action practice). Treat as hypotheses to BACKTEST, not truths.

## Setups
1. **Opening Range Breakout (ORB)**: first 15-min high/low (09:15-09:30). Long on close above ORH, short below ORL; stop at opposite side or 1xATR; skip if range > 1.5xATR (already extended).
2. **CPR (Central Pivot Range)**: pivot=(H+L+C)/3 of prior day, BC=(H+L)/2, TC=2*pivot-BC. Narrow CPR -> trending day expected; wide CPR -> range day, fade extremes. Price above TC = bullish bias, below BC = bearish.
3. **VWAP**: trade with side of VWAP; pullbacks to VWAP in a trend are entries; repeated VWAP crosses = chop, stand aside.
4. **Trend filter**: EMA9 > EMA21 and price > VWAP for longs (reverse for shorts). RSI 40-60 pullback in trend; avoid chasing RSI > 75 / < 25.
5. **Candle confirmation**: engulfing / pin bar at CPR, VWAP or ORH/ORL levels. Context first, pattern second.

## Time-of-day (IST)
- 09:15-09:30: noisy, observe only. 11:30-13:30: low volume chop, reduce size. 14:30-15:15: momentum/expiry moves. No new trades after 15:00; flat by 15:20.
- Expiry day and event days (RBI, budget, results, US Fed): size down or skip.

## Risk & psychology (non-negotiable)
- Risk <= 0.5% equity per trade; stop placed BEFORE entry; never widen stops; never average losers.
- Min reward:risk 1.5. Stop after 3 consecutive losses or daily loss limit. No revenge trading.
- Most days have no good setup: "hold" is the default.
