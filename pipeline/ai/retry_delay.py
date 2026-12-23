import random

from pipeline.settings.request_handling import FIRST_RETRY_DELAY_SECONDS, MAX_RETRY_DELAY_SECONDS


def calculate_retry_delay(attempt: int, suggested_seconds: float) -> float:
    growing_delay = FIRST_RETRY_DELAY_SECONDS * 2 ** (attempt - 1)
    return max(min(growing_delay, MAX_RETRY_DELAY_SECONDS), suggested_seconds) + random.random()
