from dataclasses import dataclass


@dataclass(frozen=True)
class ModelLimits:
    requests_per_minute: int
    requests_per_day: int


FLASH_LITE_LIMITS = ModelLimits(requests_per_minute=15, requests_per_day=500)
FLASH_LIMITS = ModelLimits(requests_per_minute=5, requests_per_day=20)

ALLOWED_MODELS = {
    "gemini-3.5-flash-lite": FLASH_LITE_LIMITS,
    "gemini-3.1-flash-lite": FLASH_LITE_LIMITS,
    "gemini-3.8-flash": FLASH_LIMITS,
}

DEFAULT_MODEL = "gemini-3.5-flash-lite"
