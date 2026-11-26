# Data policy

## Frozen source and acquisition gate

The frozen provider is Alpha Vantage's `TIME_SERIES_DAILY_ADJUSTED` endpoint. Its
official documentation describes daily raw open/high/low/close/volume, adjusted
close, and historical dividend and split events. The daily adjusted endpoint and
full-history option are premium features. Its published terms grant personal,
non-commercial use and identify commercial-use cases that include purposes beyond
private individual investment analysis, research, testing, or monitoring,
organizational use, and some commercial sharing. This repository does not
interpret whether a public report falls within those terms or assert data
redistribution rights. No account entitlement, API key, or downloaded market
data was available for this build; no dataset was redistributed.

Before an empirical run, verify account entitlement, source coverage from
2000-01-01 through the latest completed NYSE session, and the applicable use and
redistribution terms. Record the terms reference, any written agreement, provider
response semantics, and retrieval timestamp in the manifest. If the source allows
local analysis but not redistribution, put the CSV under `data/private/`;
`.gitignore` excludes that directory. Never commit credentials.
The raw execution bars and adjusted-close signal series must come from the same
identified source snapshot. Reject adjusted OHLC as execution prices.

## Required schema

The private input CSV uses these columns:

`date,open,high,low,close,adjusted_close,volume,dividend,split_coefficient`

Prices must be positive finite USD values; volume and distributions must be
nonnegative; split coefficient is 1 when no split occurs. Dates must be unique,
increasing, and exchange sessions. The loader checks OHLC consistency, duplicate
dates, date range, nulls, and weekend observations. The manifest records row
count, actual first/last date, SHA-256, rejected rows, duplicates, and missing
expected sessions when a verified XNYS calendar is available.
The input `split_coefficient` is normalized to new shares per old share (for
example, `2.0` for a 2-for-1 split); verify and document any conversion from the
provider's native split field in the manifest. Do not copy an unverified native
coefficient into this column.

## Corporate actions and event policy

Use raw OHLC for fills and marks. Use the provider's adjusted-close series only
for the month-end signal. Credit a distribution on its ex-date to the number of
shares held at the prior close; a fill on the ex-date is not entitled. Apply a
split ratio to prior-close holdings after the open fill, as specified by the
frozen event ordering. This simplified cash-credit convention does not model
payment-date receivables, withholding tax, or reinvestment. The benchmark holds
its initial shares and receives the same cash distributions.

No Treasury cash-return series is included. Cash earns zero, prominently, for
both the candidate and benchmark. This keeps the comparison aligned and avoids
treating a quoted Treasury yield as a realized cash return.

## Coverage and licensing status at publication

No empirical dataset or account entitlement was available to this build. The
applicability of provider terms to public reporting and any redistribution rights
were not verified. Therefore, actual observation dates, row count, latest-session
gap, file hash, and source-specific missing or rejected rows are not known. No
empirical backtest, stress test, or performance estimate is reported. Do not
interpret the code's deterministic synthetic unit fixtures as market evidence.
