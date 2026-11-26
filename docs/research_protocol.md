# Research protocol

## Frozen question and candidate

The question is whether the specified SPY rule retains historical performance
under execution costs and falsification diagnostics. The primary candidate is
frozen in `configs/frozen_plan.yaml`: at each completed month end, compare that
month's total-return-adjusted close with the arithmetic mean of the latest 12
month-end adjusted closes, including the current one. Hold SPY only when the close
is strictly above the mean. Compute share quantity after the close from then-known
equity and raw close, target 95% exposure, use whole shares, and fill at the next
eligible session's open. No same-close fill, short sale, leverage, or daily
rebalance is allowed. Rebalance only on a change of the monthly signal. Cash yield
is zero. A full buy rejected for affordability is not retried until the signal
changes.

The benchmark starts with the same capital and 95% initial exposure, holds SPY,
credits distributions under the same convention, uses the same zero-yield cash and
initial transaction costs, and shares the valuation dates.

## Data, periods, and exposure

The frozen data source is Alpha Vantage's daily adjusted endpoint, subject to the
acquisition and license gate in `data_policy.md`. The requested interval is
2000-01-01 through the latest completed XNYS session at run time. A run must save
actual endpoints and explain any gap from the latest completed session.

Chronological periods are 2000-2011 (initial research/engineering), 2012-2017
(validation), and 2018 onward (final evaluation). The user disclosed that Project
#1 examined historical SPY using a 200-day trend rule. All three SPY periods are
therefore labeled exposed. The final period is not a pristine holdout. Project #1's
exact dates and full trial count are unavailable, so the historical trial count is
unknown and any search-aware statistic over this repository's five variants is
incomplete.

## Costs and diagnostics

Base costs are $1 per order, a 1 bp half-spread proxy, and 1 bp adverse slippage.
The engine doubles and triples all three cost components and shifts fills by one
extra trading session. It reports net return, turnover, and drawdown. The nearby
10, 11, 12, 13, and 14 month windows are diagnostics only; they cannot replace the
primary 12-month rule.

Report annual returns, chronological subperiods, drawdown magnitude and duration,
best-month/year exclusion effects, and trade contribution concentration. Return
uncertainty uses a circular moving-block bootstrap of daily returns, 20-session
blocks, 5,000 replications, and seed 20261126. PBO uses ten contiguous blocks and
the five declared window configurations. Both are descriptive: PBO omits unknown
prior trials, and block bootstrap intervals depend on stationarity and block
length.

Metrics are calculated from daily equity: cumulative return is ending/starting
equity minus one; annualized return is geometric growth over trading sessions;
volatility is sample standard deviation of daily returns times sqrt(252); Sharpe
uses zero risk-free return and daily returns times sqrt(252); maximum drawdown is
the minimum equity/previous-peak minus one; exposure is the fraction of closes
with positive SPY holdings; turnover is absolute traded notional divided by
average equity; drawdown duration is the longest sessions below a prior peak.

## Screen, not proof

The predeclared descriptive screen is: valid data/accounting; positive primary
net excess return over the full sample; positive primary net excess return in the
2018-onward period; positive primary net excess return at 2x costs; and positive
net excess return for at least three of five windows at base cost. These criteria
only indicate whether a new, future, preregistered study may be worth considering.
Because the historical SPY periods were previously exposed, passing cannot count
as out-of-sample validation or evidence of future performance. No result from this
backtest can prove the rule free of overfitting.

## Trial registry

The repository records all five frozen window configurations, including the four
diagnostics. The user also reports a prior 200-day SPY strategy in Project #1;
details and any additional variants are not available. Searching many candidates
raises the chance that one appears successful by luck. This project's five-trial
PBO does not correct for the unknown historical search space.
