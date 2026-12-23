import pytest
from google.genai.errors import APIError

from pipeline.ai.error_translation import translate_api_error
from pipeline.ai.errors import AiConfigurationError, AnalysisFailedError, TemporaryAiError
from pipeline.domain.errors import DailyQuotaExceededError


def build_error(code, message="problem", details=None):
    return APIError(code, {"error": {"code": code, "message": message, "details": details or []}})


@pytest.mark.parametrize(
    ("error", "expected_type"),
    [
        (build_error(429), TemporaryAiError),
        (build_error(503), TemporaryAiError),
        (build_error(400, "API key not valid."), AiConfigurationError),
        (build_error(403), AiConfigurationError),
        (build_error(404), AiConfigurationError),
        (build_error(400, "The document has no pages."), AnalysisFailedError),
    ],
)
def test_error_types(error, expected_type):
    assert type(translate_api_error(error)) is expected_type


def test_daily_limit_is_not_retried():
    violation = {"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}
    error = translate_api_error(build_error(429, details=[violation]))
    assert type(error) is DailyQuotaExceededError


def test_suggested_delay_is_used():
    error = translate_api_error(build_error(429, details=[{"retryDelay": "34.5s"}]))
    assert error.suggested_delay_seconds == 34.5


def test_only_server_errors_can_be_caused_by_the_document():
    assert translate_api_error(build_error(500)).is_document_related
    assert not translate_api_error(build_error(503)).is_document_related
