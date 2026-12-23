import time
from collections.abc import Callable
from datetime import datetime, timedelta

from pipeline.rate_limiting.clock import utc_now
from pipeline.rate_limiting.request_log import RequestLog
from pipeline.settings.models import ModelLimits
from pipeline.settings.request_handling import RATE_WINDOW_MARGIN_SECONDS, RATE_WINDOW_SECONDS

RATE_WINDOW = timedelta(seconds=RATE_WINDOW_SECONDS + RATE_WINDOW_MARGIN_SECONDS)


class RequestThrottle:
    def __init__(
        self,
        request_log: RequestLog,
        model: str,
        limits: ModelLimits,
        on_wait: Callable[[float], None],
        get_now: Callable[[], datetime] = utc_now,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._request_log = request_log
        self._model = model
        self._limit = limits.paced_requests_per_minute
        self._on_wait = on_wait
        self._get_now = get_now
        self._sleep = sleep

    def wait_for_slot(self) -> None:
        wait_seconds = self.calculate_wait_seconds()
        if wait_seconds > 0:
            self._on_wait(wait_seconds)
            self._sleep(wait_seconds)

    def calculate_wait_seconds(self) -> float:
        now = self._get_now()
        recent_times = self._request_log.find_sent_times(self._model, since=now - RATE_WINDOW)
        if len(recent_times) < self._limit:
            return 0
        slot_opens_at = recent_times[-self._limit] + RATE_WINDOW
        return max((slot_opens_at - now).total_seconds(), 0)
