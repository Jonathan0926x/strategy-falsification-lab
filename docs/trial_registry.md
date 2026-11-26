# Trial registry

This registry is frozen before running any strategy variants in this repository.

| ID | Configuration | Role | Status |
| --- | --- | --- | --- |
| `project_1_spy_200_day_trend` | Historical SPY 200-day trend rule; details unavailable | Prior exposure | Previously examined; dates and full variant count unknown |
| `spy_monthly_sma_10_v1` | SPY month-end adjusted close versus 10-month average | Diagnostic | Preregistered; not run on market data |
| `spy_monthly_sma_11_v1` | SPY month-end adjusted close versus 11-month average | Diagnostic | Preregistered; not run on market data |
| `spy_monthly_sma_12_v1` | SPY month-end adjusted close versus 12-month average | Primary | Frozen; not run on market data |
| `spy_monthly_sma_13_v1` | SPY month-end adjusted close versus 13-month average | Diagnostic | Preregistered; not run on market data |
| `spy_monthly_sma_14_v1` | SPY month-end adjusted close versus 14-month average | Diagnostic | Preregistered; not run on market data |

The known count is at least six configurations. The true prior count is unknown because the Project #1 trial log is unavailable. Searching more configurations increases the probability that one looks successful by chance. The repository's PBO diagnostic covers only the five registered windows and does not correct for unknown prior work.
