# Engine design and accounting

The package separates CSV validation and provenance (`data/`), the frozen signal
(`strategies/`), fills and portfolio accounting (`engine/`), metrics (`metrics/`),
predeclared diagnostics (`validation/`), and report generation (`reports/`).

For each daily bar, the engine performs these steps in order:

1. Fill orders submitted on an earlier close at today's raw open. A split effective
   at today's open mechanically scales a pending order's share quantity; this is
   not a new strategy decision. Fills include an adverse half-spread proxy,
   additional adverse slippage, and a per-order commission. Buys that would make
   cash negative are rejected in full; no partial fill occurs.
2. Apply the split to prior-close holdings. Credit an ex-date distribution only
   to shares held at the prior close, adjusted for a same-day split. New shares
   filled on the ex-date do not receive it.
3. Accrue the frozen zero cash return.
4. Mark cash plus shares times raw close; write daily equity and drawdown.
5. At a completed month end, compute the signal from adjusted closes through that
   close only. If the signal changes, size whole shares using close-time equity and
   raw close and submit for the next eligible session (or delayed session in the
   stress run).
6. Keep an auditable order lifecycle, fill ledger, corporate-action ledger, and
   trade contribution ledger.

No same-close fill is possible: newly submitted orders enter the pending queue
after the day's open step. Holidays and weekends are handled by the supplied
exchange-session rows; the empirical loader also verifies that the rows match the
XNYS calendar. If the dataset ends before an order's scheduled session, the order
remains pending and is reported as unfilled.

The source's adjusted close drives only the signal. Raw OHLC drive fills and
marks. Dividends are credited to cash on ex-date and splits adjust shares. This is
a transparent approximation: it does not model payment-date receivables, tax,
reinvestment, auction-specific fill uncertainty, market impact, or intraday
liquidity. The spread and slippage values are proxies, not measured historical
quotes.
