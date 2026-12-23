import re
from http import HTTPStatus

from google.genai.errors import APIError

from pipeline.ai.errors import AiConfigurationError, AnalysisFailedError, TemporaryAiError
from pipeline.domain.errors import DailyQuotaExceededError
from pipeline.settings.environment import API_KEY_VARIABLE, MODEL_VARIABLE
from pipeline.settings.request_handling import TEMPORARY_STATUS_CODES

CONFIGURATION_STATUS_CODES = frozenset({401, 402, 403, 404})
SUGGESTED_DELAY_PATTERN = re.compile(r"retryDelay\W+(\d+(?:\.\d+)?)s")


def translate_api_error(error: APIError) -> Exception:
    if is_daily_quota_error(error):
        return DailyQuotaExceededError(
            "Google reports that the daily request limit is used up. Results so far are saved, "
            "so run the pipeline again after the limit resets."
        )
    if error.code in TEMPORARY_STATUS_CODES:
        return TemporaryAiError(
            f"HTTP {error.code}",
            suggested_delay_seconds=read_suggested_delay(error),
            is_document_related=error.code == HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    if is_configuration_error(error):
        return AiConfigurationError(
            f"Gemini refused the request (HTTP {error.code}): {error.message} "
            f"Check {API_KEY_VARIABLE} and {MODEL_VARIABLE} in .env."
        )
    return AnalysisFailedError(f"The AI service refused the document (HTTP {error.code})")


def is_daily_quota_error(error: APIError) -> bool:
    return error.code == HTTPStatus.TOO_MANY_REQUESTS and "PerDay" in str(error.details)


def is_configuration_error(error: APIError) -> bool:
    return error.code in CONFIGURATION_STATUS_CODES or "api key" in str(error.message).lower()


def read_suggested_delay(error: APIError) -> float:
    match = SUGGESTED_DELAY_PATTERN.search(str(error.details))
    return float(match.group(1)) if match else 0
