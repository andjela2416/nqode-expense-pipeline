from dataclasses import dataclass

from pipeline.settings.request_handling import RATE_LIMIT_USED_PERCENT


@dataclass(frozen=True)
class ModelLimits:
    requests_per_minute: int
    requests_per_day: int

    @property
    def paced_requests_per_minute(self) -> int:
        return max(self.requests_per_minute * RATE_LIMIT_USED_PERCENT // 100, 1)


FLASH_LITE_LIMITS = ModelLimits(requests_per_minute=15, requests_per_day=500)
FLASH_LIMITS = ModelLimits(requests_per_minute=5, requests_per_day=20)

ALLOWED_MODELS = {
    "gemini-3.5-flash-lite": FLASH_LITE_LIMITS,
    "gemini-3.1-flash-lite": FLASH_LITE_LIMITS,
    "gemini-3.8-flash": FLASH_LIMITS,
}

DEFAULT_MODEL = "gemini-3.5-flash-lite"
