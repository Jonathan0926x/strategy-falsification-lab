"""Enforce the frozen 2000-to-latest-completed-session sample."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from falsification_lab.data.manifest import latest_completed_session
from falsification_lab.data.schema import DataValidationError


def validate_empirical_coverage(
    bars: pd.DataFrame,
    manifest: dict,
    *,
    as_of: datetime | None = None,
    calendar=None,
) -> None:
    calendar_name = manifest.get("calendar", "XNYS")
    if calendar is None:
        try:
            import exchange_calendars as xcals
        except ImportError as exc:
            raise RuntimeError(
                "Install project dependencies to validate empirical XNYS coverage"
            ) from exc
        calendar = xcals.get_calendar(calendar_name)
    requested_start = pd.Timestamp("2000-01-01")
    expected_last = latest_completed_session(
        as_of=as_of, calendar_name=calendar_name, calendar=calendar
    )
    required_sessions = calendar.sessions_in_range(requested_start, pd.Timestamp(expected_last))
    required_sessions = required_sessions.tz_localize(None).normalize()
    observed = pd.DatetimeIndex(pd.to_datetime(bars["date"]).dt.normalize())
    missing = required_sessions.difference(observed)
    extra = observed.difference(required_sessions)
    if not observed.equals(required_sessions):
        details = []
        if len(missing):
            details.append(f"{len(missing)} missing XNYS sessions (first: {missing[0].date()})")
        if len(extra):
            details.append(f"{len(extra)} observations outside the required interval")
        raise DataValidationError(
            "Data does not span every required exchange session: " + "; ".join(details)
        )
    if manifest.get("actual_first_observation") != required_sessions[0].date().isoformat():
        raise DataValidationError("Manifest first observation does not match validated data")
    if manifest.get("actual_last_observation") != expected_last:
        raise DataValidationError(
            f"Data ends {manifest.get('actual_last_observation')}; "
            f"latest completed session is {expected_last}"
        )
    if manifest.get("row_count") != len(bars):
        raise DataValidationError("Manifest row count does not match validated observations")
    if manifest.get("missing_expected_sessions"):
        raise DataValidationError("Manifest records missing expected exchange sessions")
