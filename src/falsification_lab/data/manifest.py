"""Provenance and coverage records for a private input dataset."""

from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from falsification_lab.data.schema import REQUIRED_COLUMNS, validate_bars


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def latest_completed_session(
    as_of: datetime | None = None, calendar_name: str = "XNYS", calendar=None
) -> str:
    """Find the most recent calendar session whose close is no later than `as_of`."""
    instant = as_of or datetime.now(UTC)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    instant = instant.astimezone(UTC)
    try:
        import exchange_calendars as xcals
    except ImportError:
        return _fallback_latest_session(instant)
    if calendar is None:
        calendar = xcals.get_calendar(calendar_name)
    sessions = calendar.sessions_in_range(
        pd.Timestamp(instant.date() - pd.Timedelta(days=14)), pd.Timestamp(instant.date())
    )
    for session in reversed(sessions):
        close = calendar.session_close(session).to_pydatetime().astimezone(UTC)
        if close <= instant:
            return session.date().isoformat()
    raise ValueError("No completed exchange session found in the calendar lookback")


def _observed(day: date) -> date:
    if day.weekday() == 5:
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    last = date(year + (month == 12), 1 if month == 12 else month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _easter_sunday(year: int) -> date:
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month = (h + ell - 7 * m + 114) // 31
    day = (h + ell - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def _fallback_holidays(year: int) -> set[date]:
    fixed = [date(year, 1, 1), date(year, 7, 4), date(year, 12, 25)]
    if year >= 2022:
        fixed.append(date(year, 6, 19))
    return {
        *(_observed(day) for day in fixed),
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _easter_sunday(year) - timedelta(days=2),
        _last_weekday(year, 5, 0),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 11, 3, 4),
    }


def _fallback_latest_session(instant: datetime) -> str:
    """Small recent-date fallback; empirical gap checks still require the XNYS package."""
    eastern = ZoneInfo("America/New_York")
    local = instant.astimezone(eastern)
    for offset in range(20):
        candidate = local.date() - timedelta(days=offset)
        if candidate.weekday() >= 5 or candidate in _fallback_holidays(candidate.year):
            continue
        close_time = time(13, 0) if _is_day_after_thanksgiving(candidate) else time(16, 0)
        close = datetime.combine(candidate, close_time, tzinfo=eastern).astimezone(UTC)
        if close <= instant:
            return candidate.isoformat()
    raise ValueError("No recent weekday session found")


def _is_day_after_thanksgiving(day: date) -> bool:
    thanksgiving = _nth_weekday(day.year, 11, 3, 4)
    return day == thanksgiving + timedelta(days=1)


def build_manifest(
    path: str | Path,
    *,
    provider: str,
    dataset: str,
    source_url: str,
    retrieved_at: str,
    terms_reference: str,
    adjustment_conventions: str,
    corporate_action_conventions: str,
    calendar_name: str = "XNYS",
    as_of: datetime | None = None,
) -> dict[str, Any]:
    """Create a manifest only after full validation; preserve unknowns explicitly."""
    try:
        import exchange_calendars as xcals
    except ImportError as exc:
        raise RuntimeError(
            "Install project dependencies to validate the XNYS session calendar"
        ) from exc
    raw = pd.read_csv(path)
    bars = validate_bars(raw)
    dates = pd.DatetimeIndex(bars["date"])
    expected = xcals.get_calendar(calendar_name).sessions_in_range(dates[0], dates[-1])
    expected = expected.tz_localize(None).normalize()
    actual = pd.DatetimeIndex(dates.normalize())
    missing_sessions = expected.difference(actual)
    normalized = {str(column).strip().lower().replace(" ", "_"): column for column in raw.columns}
    duplicate_count = int(raw[normalized["date"]].duplicated().sum()) if not raw.empty else 0
    return {
        "provider": provider,
        "dataset": dataset,
        "source_url": source_url,
        "retrieved_at": retrieved_at,
        "terms_reference": terms_reference,
        "research_use_agreement_reference": None,
        "adjustment_conventions": adjustment_conventions,
        "corporate_action_conventions": corporate_action_conventions,
        "calendar": calendar_name,
        "actual_first_observation": dates[0].date().isoformat(),
        "actual_last_observation": dates[-1].date().isoformat(),
        "latest_completed_session_at_run": latest_completed_session(as_of, calendar_name),
        "gap_to_latest_completed_session_days": (
            pd.Timestamp(latest_completed_session(as_of, calendar_name)) - dates[-1]
        ).days,
        "row_count": int(len(bars)),
        "duplicate_count": duplicate_count,
        "missing_expected_sessions": [date.date().isoformat() for date in missing_sessions],
        "rejected_observations": [],
        "sha256": file_sha256(path),
        "required_fields": list(REQUIRED_COLUMNS),
        "redistribution_permitted": None,
        "local_analysis_permitted": None,
        "license_verification": "operator-attested; repository does not infer legal rights",
    }


def validate_manifest(manifest: dict[str, Any], path: str | Path) -> None:
    required = (
        "provider",
        "dataset",
        "source_url",
        "retrieved_at",
        "terms_reference",
        "adjustment_conventions",
        "corporate_action_conventions",
        "sha256",
        "redistribution_permitted",
        "local_analysis_permitted",
    )
    missing = [key for key in required if key not in manifest or manifest[key] in (None, "")]
    if missing:
        raise ValueError(f"Manifest is missing required provenance fields: {', '.join(missing)}")
    if manifest["sha256"] != file_sha256(path):
        raise ValueError("Dataset SHA-256 does not match its source manifest")
    if manifest["redistribution_permitted"] not in (True, False):
        raise ValueError("Manifest must explicitly state whether redistribution is permitted")
    if manifest["local_analysis_permitted"] is not True:
        raise ValueError("Manifest must attest that local analysis is permitted")
