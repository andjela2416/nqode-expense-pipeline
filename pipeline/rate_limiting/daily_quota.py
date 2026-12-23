from collections.abc import Callable
from datetime import datetime

from pipeline.domain.errors import DailyQuotaExceededError
from pipeline.rate_limiting.clock import utc_now
from pipeline.rate_limiting.quota_day import find_next_quota_reset, find_quota_day_start
from pipeline.rate_limiting.request_log import RequestLog
from pipeline.settings.models import ModelLimits


class DailyQuota:
    def __init__(
        self,
        request_log: RequestLog,
        model: str,
        limits: ModelLimits,
        get_now: Callable[[], datetime] = utc_now,
    ):
        self._request_log = request_log
        self._model = model
        self._limit = limits.requests_per_day
        self._get_now = get_now

    def count_used(self) -> int:
        day_start = find_quota_day_start(self._get_now())
        return len(self._request_log.find_sent_times(self._model, since=day_start))

    def count_remaining(self) -> int:
        return max(self._limit - self.count_used(), 0)

    def ensure_available(self) -> None:
        if self.count_remaining() == 0:
            reset_time = find_next_quota_reset(self._get_now()).astimezone()
            raise DailyQuotaExceededError(
                f"The daily limit of {self._limit} requests for {self._model} is used up. "
                f"It resets on {reset_time:%d %b %Y at %H:%M}. Results so far are saved, "
                "so run the pipeline again after that to continue."
            )
