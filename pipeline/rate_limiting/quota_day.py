from datetime import datetime, timedelta

from pipeline.settings.quota_reset import QUOTA_RESET_TIME, QUOTA_RESET_TIMEZONE


def find_quota_day_start(now: datetime) -> datetime:
    provider_now = now.astimezone(QUOTA_RESET_TIMEZONE)
    todays_reset = datetime.combine(
        provider_now.date(), QUOTA_RESET_TIME, tzinfo=QUOTA_RESET_TIMEZONE
    )
    return todays_reset if provider_now >= todays_reset else todays_reset - timedelta(days=1)


def find_next_quota_reset(now: datetime) -> datetime:
    return find_quota_day_start(now) + timedelta(days=1)
