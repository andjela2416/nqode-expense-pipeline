from datetime import UTC, datetime, timedelta

import pytest

from pipeline.domain.errors import DailyQuotaExceededError
from pipeline.rate_limiting.daily_quota import DailyQuota
from pipeline.rate_limiting.quota_day import find_next_quota_reset, find_quota_day_start
from pipeline.rate_limiting.request_log import RequestLog, RequestRecord
from pipeline.rate_limiting.throttle import RATE_WINDOW, RequestThrottle
from pipeline.settings.models import ModelLimits
from pipeline.settings.quota_reset import QUOTA_RESET_TIME, QUOTA_RESET_TIMEZONE

NOW = datetime(2026, 12, 23, 20, 0, tzinfo=UTC)
LIMITS = ModelLimits(requests_per_minute=5, requests_per_day=5)


def build_log(path, sent_times, model="model"):
    log = RequestLog(path / "log.jsonl")
    for sent_at in sent_times:
        log.add(
            RequestRecord(
                sent_at=sent_at,
                model=model,
                prompt_version="claim_analysis/v1",
                subject="claim 1",
                attempt=1,
                outcome="ok",
                duration_seconds=1,
                input_tokens=1,
                output_tokens=1,
                answer="line\u2028separator",
            )
        )
    return log


def build_throttle(log, waits):
    return RequestThrottle(
        log, "model", LIMITS, on_wait=waits.append, get_now=lambda: NOW, sleep=lambda _: None
    )


def test_throttle_does_not_wait_below_the_limit(tmp_path):
    waits = []
    build_throttle(build_log(tmp_path, [NOW] * 3), waits).wait_for_slot()
    assert waits == []


def test_throttle_waits_until_the_oldest_request_leaves_the_window(tmp_path):
    sent_times = [NOW - timedelta(seconds=seconds) for seconds in (50, 40, 20, 10)]
    waits = []
    build_throttle(build_log(tmp_path, sent_times), waits).wait_for_slot()
    assert waits == [RATE_WINDOW.total_seconds() - 50]


def test_throttle_keeps_a_reserve_below_the_limit(tmp_path):
    assert LIMITS.paced_requests_per_minute < LIMITS.requests_per_minute
    log = build_log(tmp_path, [NOW] * LIMITS.paced_requests_per_minute)
    assert build_throttle(log, []).calculate_wait_seconds() > 0


def test_limits_are_counted_per_model(tmp_path):
    log = build_log(tmp_path, [NOW] * 5, model="another-model")
    assert build_throttle(log, []).calculate_wait_seconds() == 0
    assert DailyQuota(log, "model", LIMITS, get_now=lambda: NOW).count_used() == 0


def test_daily_quota_survives_a_restart_and_stops_at_the_limit(tmp_path):
    build_log(tmp_path, [NOW] * 5)
    quota = DailyQuota(RequestLog(tmp_path / "log.jsonl"), "model", LIMITS, get_now=lambda: NOW)
    assert quota.count_remaining() == 0
    with pytest.raises(DailyQuotaExceededError):
        quota.ensure_available()


def test_requests_before_the_reset_do_not_count(tmp_path):
    reset = find_quota_day_start(NOW)
    log = build_log(tmp_path, [reset - timedelta(seconds=1), reset])
    assert DailyQuota(log, "model", LIMITS, get_now=lambda: NOW).count_used() == 1


def test_quota_day_follows_the_configured_reset():
    start = find_quota_day_start(NOW)
    assert start.timetz().replace(tzinfo=None) == QUOTA_RESET_TIME
    assert start.tzinfo == QUOTA_RESET_TIMEZONE
    assert start <= NOW < find_next_quota_reset(NOW)


def test_broken_log_line_is_ignored(tmp_path):
    build_log(tmp_path, [NOW])
    path = tmp_path / "log.jsonl"
    path.write_text(path.read_text(encoding="utf-8") + '{"sent_at": "20', encoding="utf-8")
    assert len(RequestLog(path).find_sent_times("model", since=NOW)) == 1
