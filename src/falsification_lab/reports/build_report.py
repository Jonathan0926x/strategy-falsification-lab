"""Generate a DOCX and matching PDF paper from saved run artifacts."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

REFERENCES = [
    "Alpha Vantage. (n.d.). API documentation: TIME_SERIES_DAILY_ADJUSTED. https://www.alphavantage.co/documentation/",
    "Alpha Vantage. (n.d.). Terms of service. https://www.alphavantage.co/terms_of_service/",
    "Bailey, D. H., Borwein, J. M., López de Prado, M., & Zhu, Q. J. (2017). The probability of backtest overfitting. https://carmamaths.org/resources/jon/backtest2.pdf",
    "Bailey, D. H., & López de Prado, M. (2014). The deflated Sharpe ratio: Correcting for selection bias, backtest overfitting and non-normality. https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf",
    "White, H. (2000). A reality check for data snooping. Econometrica, 68(5), 1097–1126. https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf",
    "NYSE. (n.d.). Holidays and trading hours. https://www.nyse.com/trade/hours-calendars",
]


def _pct(value) -> str:
    return "Not computed" if value is None else f"{float(value):.2%}"


def _num(value) -> str:
    return "Not computed" if value is None else f"{float(value):,.2f}"


def _table_groups(table_data) -> list[tuple[str | None, list[list[str]]]]:
    if not table_data:
        return []
    if isinstance(table_data[0], tuple):
        return table_data
    return [(None, table_data)]


def _sections(record: dict) -> tuple[str, list[tuple[str, list[str], list[list[str]]]]]:
    title = "Strategy Falsification Lab SPY Monthly Trend Study"
    if not record.get("empirical_analysis_completed", False):
        latest = record.get("latest_completed_session", "Not determined")
        reason = record.get("reason", "Required data and provenance were unavailable.")
        return title, [
            (
                "Abstract",
                [
                    "This paper freezes and documents a daily-bar research engine for a monthly SPY trend rule, but reports no empirical performance estimate. No price dataset or provider manifest was available, so no market-data strategy variant was run. The report records the frozen hypothesis, execution assumptions, chronological design, and falsification checks required before an empirical evaluation. Project #1 previously examined historical SPY using a 200-day trend rule; all SPY periods here are exposed, and the proposed final period is not an untouched holdout. Software fixtures validate implementation behavior only and do not establish an investment edge or future performance."
                ],
                [],
            ),
            (
                "Introduction",
                [
                    "Historical returns can reflect a durable signal, execution assumptions, data errors, or selection among many tried rules. This project treats backtesting as a falsification exercise: specify a candidate before evaluation, model next-session execution and costs, preserve order and fill ledgers, and define diagnostic checks in advance.",
                    "A backtest cannot establish that a strategy is free of overfitting or will work in the future. Prior examination of SPY history further limits any claim of untouched validation.",
                ],
                [],
            ),
            (
                "Research question and hypotheses",
                [
                    "Research question: does the frozen SPY monthly trend rule retain historical performance after realistic execution assumptions and tests designed to expose data errors, selection, and overfitting? The descriptive null is no positive net excess return versus matched SPY buy-and-hold; the alternative is positive historical net excess return under the frozen assumptions. Neither is evaluated because the data gate did not pass."
                ],
                [],
            ),
            (
                "Data",
                [
                    "The frozen provider and dataset are Alpha Vantage TIME_SERIES_DAILY_ADJUSTED. Its official documentation describes daily raw OHLCV, adjusted close, and historical dividend and split events; the adjusted endpoint and full history are premium features (Alpha Vantage, n.d.). Published terms grant personal, non-commercial use and identify commercial-use cases that include purposes beyond private individual investment analysis, research, testing, or monitoring, organizational use, and some commercial sharing (Alpha Vantage, n.d.). This report does not determine whether those terms permit this public report or data redistribution. No account entitlement or local data file was available, so the project did not retrieve data.",
                    f"The latest completed XNYS session at the local availability check was {latest}, based on the NYSE holidays and trading-hours calendar. The actual first and last observations, row count, data hash, missing sessions, rejected rows, and gap from that session are unknown because no input file was available. {reason}",
                ],
                [
                    ["Data item", "Observed status"],
                    [
                        "Provider / dataset",
                        "Alpha Vantage / TIME_SERIES_DAILY_ADJUSTED (frozen source specification)",
                    ],
                    ["Actual first / last observation", "Unknown; no dataset acquired"],
                    ["Row count / SHA-256", "Unavailable"],
                    ["Latest completed XNYS session", str(latest)],
                    ["Gap to latest session", "Not computable without observations"],
                    [
                        "License and coverage gate",
                        "Account entitlement, public-use terms, and coverage not verified",
                    ],
                ],
            ),
            (
                "Methods",
                [
                    "At each completed month end, compare the total-return-adjusted close with the arithmetic average of the latest 12 month-end adjusted closes, including the current month. Hold SPY only if the close is strictly above the average. Compute the signal after the close; fill at the next eligible session open. Target 95% exposure, use whole shares sized from signal-time equity and raw close, and change exposure only when the monthly signal changes. No same-close fill, shorting, leverage, or daily rebalance is allowed.",
                    "Fills use raw OHLC. Base costs are $1 per order, a 1 bp half-spread proxy, and 1 bp adverse slippage. Reject unaffordable buys in full. Credit dividends on ex-date to prior-close holdings; apply splits to prior holdings. Cash earns zero. The matched benchmark begins with 95% exposure and uses the same cash, corporate-action, date, and cost conventions. The protocol registers PBO and reports no Deflated Sharpe Ratio because unknown prior trial counts make its selection input incomplete (Bailey & López de Prado, 2014).",
                ],
                [],
            ),
            (
                "Experimental design and predeclared validation",
                [
                    "The requested interval is 2000-01-01 through the latest completed XNYS session at run time. Chronological periods are 2000-2011, 2012-2017, and 2018 onward. Project #1 examined a historical 200-day SPY trend rule; all periods are therefore labeled exposed and the final period is not a pristine holdout. The known trial count is at least six (one reported prior strategy plus five frozen configurations); the true historical count is unknown.",
                    "The plan predeclares 1x/2x/3x cost, an additional one-session delay, 10-14 month diagnostics, annual and period returns, best-month/year and trade-contribution concentration, a 20-session circular moving-block bootstrap (5,000 replications, seed 20261126), and five-candidate PBO using ten contiguous blocks. None was run on market data. The bootstrap interval depends on the chosen block length and cannot correct selection; a Reality Check would require all tested rules, which are not recorded here (White, 2000).",
                ],
                [],
            ),
            (
                "Results",
                [
                    "Empirical analysis completed: no. Strategy performance and benchmark comparison are not computed. Reporting numerical returns, risk, turnover, or confidence intervals without an observed dataset would fabricate empirical evidence."
                ],
                [
                    ["Primary output", "Status"],
                    ["Candidate and benchmark performance", "Not computed: no price data"],
                    ["Annual / chronological-period returns", "Not computed: no price data"],
                    ["Data manifest / hash", "Unavailable: no input file"],
                ],
            ),
            (
                "Stress tests and overfit diagnostics",
                [
                    "Execution-cost stress, delayed fills, parameter stability, concentration, bootstrap uncertainty, and PBO estimates are not available because no market dataset passed the source gate. Synthetic fixtures are used only for deterministic implementation tests and never as performance evidence.",
                    "A future PBO over the five registered windows would omit unknown Project #1 variants and other prior research. It would not be a certificate against data snooping (Bailey et al., 2017; White, 2000).",
                ],
                [
                    ["Predeclared check", "Empirical status"],
                    ["1x/2x/3x costs and delayed fill", "Not run: no price data"],
                    ["10/11/12/13/14 month windows", "Not run: no price data"],
                    ["Bootstrap / PBO / concentration", "Not run: no price data"],
                ],
            ),
            (
                "Discussion",
                [
                    "The result supports a software and protocol deliverable, not a conclusion about historical strategy performance. The data gate prevented an unsupported performance claim. The next research step is to obtain a complete dataset under documented local-use terms, record its methodology and provenance, and rerun the frozen configuration."
                ],
                [],
            ),
            (
                "Limitations",
                [
                    "No market data were acquired. Provider entitlement, exact coverage, revision behavior, and applicability of source terms to public reporting were not verified. Every SPY period was previously exposed. The cost model uses spread and slippage proxies rather than historical quotes and does not estimate market impact. Dividend credit on ex-date omits payment timing, tax, and reinvestment. Cash yield is zero. Bootstrap and PBO methods retain their stated assumptions and cannot correct for unknown prior selection."
                ],
                [],
            ),
            (
                "Conclusion",
                [
                    "No claim about a durable SPY trend edge is supported because empirical analysis was unavailable. The candidate and falsification protocol are frozen for a licensed data run. Any favorable result on exposed history would motivate, at most, a separately preregistered future evaluation; it would not prove freedom from overfitting or future success."
                ],
                [],
            ),
            ("References", REFERENCES, []),
            (
                "Appendices",
                [
                    "Appendix A. Frozen configuration: configs/frozen_plan.yaml. Starting capital $100,000; target exposure 95%; $1 per order; 1 bp half-spread proxy; 1 bp adverse slippage; zero cash yield; whole shares; 252-session annualization.",
                    "Appendix B. Trial registry: Project #1's 200-day SPY rule is known prior exposure; its exact dates and total variant count are unavailable. The current five configurations are 10, 11, 12 (primary), 13, and 14 months.",
                    "Appendix C. Metric definitions: cumulative return is ending equity / starting capital - 1; annualized return compounds across observed sessions using 252 sessions per year; volatility is sample daily-return standard deviation times sqrt(252); Sharpe uses zero risk-free return; drawdown is decline from a prior equity peak; exposure is the fraction of closes with SPY shares; turnover is absolute traded notional / average equity.",
                    "Appendix D. Run metadata: no market dataset or empirical analysis was available at publication. See empirical_status.json for the checked input path, time, and latest completed session.",
                ],
                [],
            ),
        ]

    return _actual_sections(record, title)


def _actual_sections(record: dict, title: str) -> tuple[str, list]:
    primary = record["primary_net"]
    gross = record["primary_before_costs"]
    benchmark = record["benchmark_net"]
    cash = record["cash_zero_yield"]
    manifest = record["data_manifest"]
    metadata = record["run_metadata"]

    result_table = [
        ["Metric", "Candidate net", "Candidate before costs", "Benchmark net"],
        [
            "Starting equity",
            _num(primary["starting_equity"]),
            _num(gross["starting_equity"]),
            _num(benchmark["starting_equity"]),
        ],
        [
            "Ending equity",
            _num(primary["ending_equity"]),
            _num(gross["ending_equity"]),
            _num(benchmark["ending_equity"]),
        ],
        [
            "Cumulative return",
            _pct(primary["cumulative_return"]),
            _pct(gross["cumulative_return"]),
            _pct(benchmark["cumulative_return"]),
        ],
        [
            "Annualized return",
            _pct(primary["annualized_return"]),
            _pct(gross["annualized_return"]),
            _pct(benchmark["annualized_return"]),
        ],
        [
            "Annualized volatility",
            _pct(primary["annualized_volatility"]),
            _pct(gross["annualized_volatility"]),
            _pct(benchmark["annualized_volatility"]),
        ],
        [
            "Maximum drawdown",
            _pct(primary["maximum_drawdown"]),
            _pct(gross["maximum_drawdown"]),
            _pct(benchmark["maximum_drawdown"]),
        ],
        [
            "Drawdown duration sessions",
            str(primary["maximum_drawdown_duration_sessions"]),
            str(gross["maximum_drawdown_duration_sessions"]),
            str(benchmark["maximum_drawdown_duration_sessions"]),
        ],
        [
            "Sharpe, zero risk-free",
            f"{primary['sharpe_ratio']:.3f}",
            f"{gross['sharpe_ratio']:.3f}",
            f"{benchmark['sharpe_ratio']:.3f}",
        ],
        [
            "Exposure",
            _pct(primary["exposure_fraction"]),
            _pct(gross["exposure_fraction"]),
            _pct(benchmark["exposure_fraction"]),
        ],
        [
            "Turnover",
            f"{primary['turnover']:.3f}",
            f"{gross['turnover']:.3f}",
            f"{benchmark['turnover']:.3f}",
        ],
        [
            "Filled / rejected orders",
            f"{primary['orders_filled']} / {primary['orders_rejected']}",
            f"{gross['orders_filled']} / {gross['orders_rejected']}",
            f"{benchmark['orders_filled']} / {benchmark['orders_rejected']}",
        ],
        [
            "Commission",
            _num(primary["commission_total"]),
            _num(gross["commission_total"]),
            _num(benchmark["commission_total"]),
        ],
        [
            "Estimated spread",
            _num(primary["estimated_spread_total"]),
            _num(gross["estimated_spread_total"]),
            _num(benchmark["estimated_spread_total"]),
        ],
        [
            "Estimated slippage",
            _num(primary["estimated_slippage_total"]),
            _num(gross["estimated_slippage_total"]),
            _num(benchmark["estimated_slippage_total"]),
        ],
        [
            "Total modeled costs",
            _num(primary["modeled_cost_total"]),
            _num(gross["modeled_cost_total"]),
            _num(benchmark["modeled_cost_total"]),
        ],
        [
            "Net excess return vs benchmark",
            _pct(record["net_excess_return_vs_benchmark"]),
            "-",
            "-",
        ],
    ]
    cash_table = [
        ["Zero-yield cash baseline", "Value"],
        ["Starting equity", _num(cash["starting_equity"])],
        ["Ending equity", _num(cash["ending_equity"])],
        ["Cumulative return", _pct(cash["cumulative_return"])],
        ["Annualized return", _pct(cash["annualized_return"])],
    ]
    data_table = [
        ["Data manifest item", "Recorded value"],
        ["Provider / dataset", f"{manifest.get('provider')} / {manifest.get('dataset')}"],
        ["Source", str(manifest.get("source_url"))],
        ["Retrieval time", str(manifest.get("retrieved_at"))],
        [
            "Actual observations",
            f"{manifest.get('actual_first_observation')} to {manifest.get('actual_last_observation')}",
        ],
        ["Rows / SHA-256", f"{manifest.get('row_count')} / {manifest.get('sha256')}"],
        [
            "Gap to latest session (calendar days)",
            str(manifest.get("gap_to_latest_completed_session_days")),
        ],
        ["Missing expected sessions", str(len(manifest.get("missing_expected_sessions", [])))],
        ["Adjustment conventions", str(manifest.get("adjustment_conventions"))],
        ["Corporate-action conventions", str(manifest.get("corporate_action_conventions"))],
        [
            "Terms reference / research agreement",
            f"{manifest.get('terms_reference')} / {manifest.get('research_use_agreement_reference')}",
        ],
    ]
    cost_table = [["Cost multiple", "Net return", "Excess return", "Max drawdown", "Turnover"]]
    for row in record["execution_cost_stress"]:
        cost_table.append(
            [
                str(row["cost_multiplier"]),
                _pct(row["cumulative_return"]),
                _pct(row["excess_return_vs_benchmark"]),
                _pct(row["maximum_drawdown"]),
                f"{row['turnover']:.3f}",
            ]
        )
    delay = record["delayed_fill"]
    delayed_table = [
        ["Fill rule", "Net return", "Excess return", "Max drawdown", "Turnover"],
        [
            "Next eligible open",
            _pct(primary["cumulative_return"]),
            _pct(primary["excess_return_vs_benchmark"]),
            _pct(primary["maximum_drawdown"]),
            f"{primary['turnover']:.3f}",
        ],
        [
            "One extra session",
            _pct(delay["cumulative_return"]),
            _pct(delay["excess_return_vs_benchmark"]),
            _pct(delay["maximum_drawdown"]),
            f"{delay['turnover']:.3f}",
        ],
    ]
    parameter_table = [
        ["Window (months)", "Annualized return", "Net excess", "Max drawdown", "Turnover"]
    ]
    for row in record["parameter_stability"]:
        parameter_table.append(
            [
                str(row["window_months"]),
                _pct(row["annualized_return"]),
                _pct(row["excess_return_vs_benchmark"]),
                _pct(row["maximum_drawdown"]),
                f"{row['turnover']:.3f}",
            ]
        )
    period_table = [["Chronological period", "Candidate net", "Benchmark net", "Excess"]]
    for name, values in record["chronological_period_returns"].items():
        period_table.append(
            [
                name.replace("_", " "),
                _pct(values["candidate_return"]),
                _pct(values["benchmark_return"]),
                _pct(values["excess_return"]),
            ]
        )
    annual_table = [["Year", "Candidate return"]]
    annual_table.extend(
        [[str(year), _pct(value)] for year, value in primary["annual_returns"].items()]
    )
    ci = record["uncertainty"]["annualized_return_ci_95"]
    uncertainty_table = [
        ["Bootstrap setting", "Value"],
        ["Method", record["uncertainty"]["method"]],
        ["95% annualized-return interval", f"{_pct(ci[0])} to {_pct(ci[1])}"],
        [
            "Block length / replications",
            f"{record['uncertainty']['block_length_sessions']} sessions / {record['uncertainty']['replications']}",
        ],
        ["Random seed", str(record["uncertainty"]["seed"])],
    ]
    concentration = record["concentration"]
    concentration_table = [
        ["Concentration diagnostic", "Observed result"],
        ["Best month return", _pct(concentration["best_month_return"])],
        [
            "Cumulative return excluding best month",
            _pct(concentration["return_excluding_best_month"]),
        ],
        ["Best year return", _pct(concentration["best_year_return"])],
        [
            "Cumulative return excluding best year",
            _pct(concentration["return_excluding_best_year"]),
        ],
        [
            "Return excluding strongest trade contribution",
            _pct(concentration["return_excluding_strongest_trade_contribution"]),
        ],
        [
            "Return excluding top three trade contributions",
            _pct(concentration["return_excluding_top_three_trade_contributions"]),
        ],
        ["Closed / open trade campaigns", str(concentration["trade_count"])],
        [
            "Top five trade contributions (USD)",
            ", ".join(_num(value) for value in concentration["top_trade_contributions"]),
        ],
    ]
    pbo = record["pbo"]
    screen = record["predeclared_screen"]
    screen_table = [["Predeclared condition", "Outcome", "Observed value"]]
    for check in screen["checks"]:
        observed = check.get("observed_excess_return", check.get("positive_windows", "Validated"))
        if isinstance(observed, float):
            observed_text = _pct(observed)
        else:
            observed_text = str(observed)
        screen_table.append(
            [
                check["criterion"].replace("_", " "),
                "Pass" if check["passed"] else "Fail",
                observed_text,
            ]
        )
    pbo_text = (
        f"PBO estimate: {pbo['pbo_estimate']:.3f} across {pbo['split_count']} splits and "
        f"{len(pbo['candidate_names'])} registered windows. It omits unknown prior trials and "
        "depends on the chosen contiguous partition; it is descriptive, not a certificate."
    )
    registry = record.get("trial_registry", {}).get("preregistered_candidates", [])
    registry_table = [["Trial ID", "Window", "Role"]]
    registry_table.extend([[item["id"], str(item["months"]), item["role"]] for item in registry])
    abstract = (
        f"With {manifest.get('row_count')} observations from {manifest.get('actual_first_observation')} "
        f"through {manifest.get('actual_last_observation')}, the candidate's net cumulative return was "
        f"{_pct(primary['cumulative_return'])}, compared with {_pct(benchmark['cumulative_return'])} "
        f"for matched buy-and-hold and {_pct(cash['cumulative_return'])} for zero-yield cash. Net "
        f"excess return was {_pct(record['net_excess_return_vs_benchmark'])}. These results describe "
        "one exposed historical sample and do not establish freedom from overfitting or future performance."
    )
    return title, [
        ("Abstract", [abstract], []),
        (
            "Introduction",
            [
                "The study evaluates whether the predeclared SPY monthly trend rule retains performance under execution costs and diagnostics for data errors and selection."
            ],
            [],
        ),
        (
            "Research question and hypotheses",
            [
                "The primary comparison is net excess return against matched 95% SPY buy-and-hold on identical dates with the same cash and corporate-action conventions."
            ],
            [],
        ),
        (
            "Data",
            [
                "The input passed schema, source-manifest, file-hash, and XNYS-session checks. The provider's adjustment and corporate-action conventions are recorded below; no point-in-time or survivorship-free claim is made."
            ],
            [("Data provenance", data_table)],
        ),
        (
            "Methods",
            [
                "The frozen rule uses the current month-end adjusted close and the mean of the latest 12 month-end adjusted closes. Signals occur after the close; orders fill at the next eligible raw open. Target exposure is 95%, shares are whole, cash yield is zero, and a full unaffordable buy is rejected. Base costs are $1 per order, 1 bp half-spread, and 1 bp adverse slippage. Dividends are cash credited to prior-close holdings and splits adjust those holdings."
            ],
            [],
        ),
        (
            "Experimental design and predeclared validation",
            [
                "Chronological splits are 2000-2011, 2012-2017, and 2018 through the last observation. Project #1 exposed historical SPY and a 200-day trend rule; all periods are exposed, and the final period is not an untouched holdout. The known trial count is at least six; the true prior count is unknown."
            ],
            [("Frozen window registry", registry_table)],
        ),
        (
            "Results",
            [
                "All figures are computed from the saved daily equity and order ledgers. The cash baseline earns zero, and Sharpe uses a zero risk-free rate. Annual returns are shown by calendar year."
            ],
            [
                ("Net and before-cost comparison", result_table),
                ("Matched cash baseline", cash_table),
                ("Chronological subperiods", period_table),
                ("Annual candidate returns", annual_table),
            ],
        ),
        (
            "Stress tests and overfit diagnostics",
            [
                pbo_text,
                "The strongest-trade exclusion subtracts ledger-attributed trade contribution from ending equity without rerunning the strategy; it is an attribution diagnostic, not a tradable counterfactual. Bootstrap intervals depend on the chosen block length and observed sample.",
            ],
            [
                ("Execution-cost stress", cost_table),
                ("Delayed fill", delayed_table),
                ("Parameter stability", parameter_table),
                ("Circular moving-block bootstrap", uncertainty_table),
                ("Concentration", concentration_table),
                ("Predeclared screen", screen_table),
            ],
        ),
        (
            "Discussion",
            [
                f"The predeclared screen {'passed' if screen['passed'] else 'failed'} on this exposed sample. "
                "Its purpose is only to inform whether a new future preregistered test may be worth considering. "
                "Positive return or Sharpe does not show that the rule will persist."
            ],
            [],
        ),
        (
            "Limitations",
            [
                "The spread and slippage inputs are proxies, not historical quotes; market impact, dividend payment timing, tax, and reinvestment are not modeled. Cash earns zero. PBO covers only the five registered windows, and the full historical trial count is unknown."
            ],
            [],
        ),
        (
            "Conclusion",
            [
                (
                    "The predeclared screen passed, which can at most motivate consideration of a separate "
                    "future preregistered evaluation. This exposed historical result is not out-of-sample "
                    "validation and does not establish an edge or future performance."
                    if screen["passed"]
                    else "The predeclared screen failed on this exposed historical sample. It does not "
                    "support further work on this candidate without a separately preregistered future "
                    "evaluation."
                )
            ],
            [],
        ),
        ("References", REFERENCES, []),
        (
            "Appendices",
            [
                f"Software version {metadata['software_version']}; run timestamp {metadata['run_timestamp_utc']}; configuration SHA-256 {metadata['config_sha256']}; input SHA-256 {metadata['data_sha256']}. The output directory also contains daily equity, order, fill, corporate-action, and trade ledgers. Metric definitions are in docs/research_protocol.md."
            ],
            [],
        ),
    ]


def _docx(title: str, sections: list, path: Path) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    page = doc.sections[0]
    page.top_margin = page.bottom_margin = Inches(1)
    page.left_margin = page.right_margin = Inches(1)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.line_spacing = 2.0
    title_style = doc.styles["Title"]
    title_style.font.name = "Times New Roman"
    title_style.font.size = Pt(16)
    title_style.font.color.rgb = RGBColor(0, 0, 0)
    title_style.paragraph_format.line_spacing = 2.0
    for style_name in ("Heading 1", "Heading 2"):
        style = doc.styles[style_name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(12)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.paragraph_format.line_spacing = 2.0
    p = doc.add_paragraph(style="Title")
    p.paragraph_format.space_before = Pt(150)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    r.font.color.rgb = RGBColor(0, 0, 0)
    for line in ("Strategy Falsification Lab", "Research report | 26 November 2026"):
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()
    for heading, paragraphs, tables in sections:
        doc.add_heading(heading, level=1)
        for text in paragraphs:
            p = doc.add_paragraph(text)
            p.paragraph_format.first_line_indent = Inches(0.5)
            p.paragraph_format.line_spacing = 2.0
            p.paragraph_format.keep_together = True
        for caption, rows_data in _table_groups(tables):
            if caption:
                p = doc.add_paragraph(caption)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_before = Pt(6)
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(10)
                    run.bold = True
            table = doc.add_table(rows=0, cols=len(rows_data[0]))
            table.style = "Table Grid"
            table.autofit = False
            widths = {
                2: [Inches(2.1), Inches(4.4)],
                3: [Inches(2.0), Inches(2.25), Inches(2.25)],
                4: [Inches(2.0), Inches(1.5), Inches(1.5), Inches(1.5)],
                5: [Inches(0.9), Inches(1.4), Inches(1.4), Inches(1.4), Inches(1.4)],
            }.get(len(rows_data[0]), [Inches(6.5 / len(rows_data[0]))] * len(rows_data[0]))
            for row_index, row in enumerate(rows_data):
                added_row = table.add_row()
                cells = added_row.cells
                for cell, value, width in zip(cells, row, widths, strict=True):
                    cell.text = str(value)
                    cell.width = width
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.line_spacing = 1.0
                        for run in paragraph.runs:
                            run.font.name = "Times New Roman"
                            run.font.size = Pt(9)
                if row_index == 0:
                    tr_pr = added_row._tr.get_or_add_trPr()
                    header_repeat = OxmlElement("w:tblHeader")
                    header_repeat.set(qn("w:val"), "true")
                    tr_pr.append(header_repeat)
                    for cell in cells:
                        shading = OxmlElement("w:shd")
                        shading.set(qn("w:fill"), "DCE6F1")
                        cell._tc.get_or_add_tcPr().append(shading)
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
    footer = page.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    doc.save(path)


def _pdf(title: str, sections: list, path: Path) -> None:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    base = getSampleStyleSheet()["BodyText"]
    body = ParagraphStyle(
        "PaperBody",
        parent=base,
        fontName="Times-Roman",
        fontSize=12,
        leading=24,
        firstLineIndent=0.5 * inch,
        alignment=0,
        spaceAfter=0,
    )
    heading = ParagraphStyle(
        "PaperHeading",
        parent=base,
        fontName="Times-Bold",
        fontSize=12,
        leading=24,
        spaceBefore=8,
        spaceAfter=0,
        keepWithNext=True,
    )
    cover = ParagraphStyle(
        "PaperCover",
        parent=body,
        fontName="Times-Bold",
        fontSize=16,
        alignment=TA_CENTER,
        firstLineIndent=0,
    )
    cell = ParagraphStyle(
        "PaperTable",
        parent=body,
        fontName="Times-Roman",
        fontSize=8.5,
        leading=11,
        firstLineIndent=0,
        alignment=0,
    )
    story = [
        Spacer(1, 2.2 * inch),
        Paragraph(escape(title), cover),
        Spacer(1, 0.25 * inch),
        Paragraph(
            "Strategy Falsification Lab",
            ParagraphStyle("Author", parent=body, alignment=TA_CENTER, firstLineIndent=0),
        ),
        Paragraph(
            "Research report | 26 November 2026",
            ParagraphStyle("Date", parent=body, alignment=TA_CENTER, firstLineIndent=0),
        ),
        PageBreak(),
    ]
    for section_title, paragraphs, tables in sections:
        story.append(Paragraph(escape(section_title), heading))
        story.extend(Paragraph(escape(text).replace("\n", "<br/>"), body) for text in paragraphs)
        for caption, rows_data in _table_groups(tables):
            if caption:
                story.append(Paragraph(escape(caption), heading))
            rows = [[Paragraph(escape(str(value)), cell) for value in row] for row in rows_data]
            widths = {
                2: [2.1 * inch, 4.4 * inch],
                3: [2.0 * inch, 2.25 * inch, 2.25 * inch],
                4: [2.0 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch],
                5: [0.9 * inch, 1.4 * inch, 1.4 * inch, 1.4 * inch, 1.4 * inch],
            }.get(len(rows_data[0]), [6.5 * inch / len(rows_data[0])] * len(rows_data[0]))
            table = Table(rows, colWidths=widths, repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F1")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 5),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.extend([Spacer(1, 5), table, Spacer(1, 8)])

    def page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 10)
        canvas.drawCentredString(letter[0] / 2, 0.5 * inch, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        leftMargin=inch,
        rightMargin=inch,
        topMargin=inch,
        bottomMargin=inch,
        title=title,
    )
    doc.build(story, onFirstPage=page_number, onLaterPages=page_number)


def build_report(record: dict, output_dir: str | Path) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    title, sections = _sections(record)
    docx_path, pdf_path = output / "research_report.docx", output / "research_report.pdf"
    _docx(title, sections, docx_path)
    _pdf(title, sections, pdf_path)
    return docx_path, pdf_path


def write_status(record: dict, path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
