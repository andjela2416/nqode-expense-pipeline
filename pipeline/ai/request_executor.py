import time
from collections.abc import Callable
from datetime import datetime

from pydantic import BaseModel

from pipeline.ai.client import AiAnswer, GeminiClient
from pipeline.ai.errors import (
    AiServiceUnavailableError,
    AnalysisFailedError,
    InvalidAnswerError,
    TemporaryAiError,
)
from pipeline.ai.response_parser import parse_answer
from pipeline.ai.retry_delay import calculate_retry_delay
from pipeline.prompts.prompt_builder import Prompt
from pipeline.rate_limiting.clock import utc_now
from pipeline.rate_limiting.daily_quota import DailyQuota
from pipeline.rate_limiting.request_log import RequestLog, RequestRecord
from pipeline.rate_limiting.throttle import RequestThrottle
from pipeline.settings.request_handling import MAX_ATTEMPTS


class RequestExecutor:
    def __init__(
        self,
        client: GeminiClient,
        model: str,
        request_log: RequestLog,
        daily_quota: DailyQuota,
        throttle: RequestThrottle,
        on_retry: Callable[[int, float, str], None],
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._client = client
        self._model = model
        self._request_log = request_log
        self._daily_quota = daily_quota
        self._throttle = throttle
        self._on_retry = on_retry
        self._sleep = sleep

    def execute[AnswerT: BaseModel](self, prompt: Prompt, answer_type: type[AnswerT]) -> AnswerT:
        for attempt in range(1, MAX_ATTEMPTS):
            try:
                return self._send(prompt, answer_type, attempt)
            except TemporaryAiError as error:
                self._wait_before_retry(attempt, error)
        try:
            return self._send(prompt, answer_type, MAX_ATTEMPTS)
        except TemporaryAiError as error:
            raise create_final_error(error) from error

    def _send[AnswerT: BaseModel](
        self, prompt: Prompt, answer_type: type[AnswerT], attempt: int
    ) -> AnswerT:
        self._daily_quota.ensure_available()
        self._throttle.wait_for_slot()
        sent_at = utc_now()
        answer = None
        outcome = "interrupted"
        try:
            answer = self._client.generate(prompt, answer_type)
            parsed_answer = parse_answer(answer.text, answer_type)
            outcome = "ok"
            return parsed_answer
        except Exception as error:
            outcome = f"{type(error).__name__}: {error}"
            raise
        finally:
            self._request_log.add(
                build_record(self._model, prompt, attempt, sent_at, outcome, answer)
            )

    def _wait_before_retry(self, attempt: int, error: TemporaryAiError) -> None:
        delay = 0.0
        if not isinstance(error, InvalidAnswerError):
            delay = calculate_retry_delay(attempt, error.suggested_delay_seconds)
        self._on_retry(attempt, delay, str(error))
        self._sleep(delay)


def build_record(
    model: str,
    prompt: Prompt,
    attempt: int,
    sent_at: datetime,
    outcome: str,
    answer: AiAnswer | None,
) -> RequestRecord:
    return RequestRecord(
        sent_at=sent_at,
        model=model,
        prompt_version=prompt.version,
        subject=prompt.subject,
        attempt=attempt,
        outcome=outcome,
        duration_seconds=round((utc_now() - sent_at).total_seconds(), 2),
        input_tokens=answer.input_tokens if answer else None,
        output_tokens=answer.output_tokens if answer else None,
        answer=answer.text if answer else None,
    )


def create_final_error(error: TemporaryAiError) -> Exception:
    if error.is_document_related:
        return AnalysisFailedError(
            f"The AI could not analyze the document after {MAX_ATTEMPTS} attempts"
        )
    return AiServiceUnavailableError(
        f"The AI service did not answer after {MAX_ATTEMPTS} attempts ({error}). "
        "Results so far are saved, so run the pipeline again later to continue."
    )
