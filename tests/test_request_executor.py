import pytest

from pipeline.ai.client import AiAnswer
from pipeline.ai.errors import AiServiceUnavailableError, AnalysisFailedError, TemporaryAiError
from pipeline.ai.request_executor import RequestExecutor
from pipeline.domain.claim_analysis import ClaimAnalysis
from pipeline.prompts.prompt_builder import Prompt
from pipeline.rate_limiting.daily_quota import DailyQuota
from pipeline.rate_limiting.request_log import RequestLog
from pipeline.rate_limiting.throttle import RequestThrottle
from pipeline.settings.models import ModelLimits
from pipeline.settings.request_handling import MAX_ATTEMPTS
from tests.builders import build_analysis

PROMPT = Prompt(version="claim_analysis/v1", subject="claim 1", instructions="", parts=[])
GOOD_ANSWER = AiAnswer(build_analysis().model_dump_json(), input_tokens=10, output_tokens=5)
BROKEN_ANSWER = AiAnswer('{"category": "food"}', input_tokens=10, output_tokens=5)
OVERLOADED = TemporaryAiError("HTTP 503", suggested_delay_seconds=30)


class FakeClient:
    def __init__(self, *responses):
        self._responses = list(responses)

    def generate(self, prompt, answer_type):
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class ExecutorSetup:
    def __init__(self, path, *responses):
        limits = ModelLimits(requests_per_minute=100, requests_per_day=100)
        self.log_path = path / "log.jsonl"
        self.delays = []
        log = RequestLog(self.log_path)
        self.executor = RequestExecutor(
            client=FakeClient(*responses),
            model="model",
            request_log=log,
            daily_quota=DailyQuota(log, "model", limits),
            throttle=RequestThrottle(log, "model", limits, on_wait=lambda _: None),
            on_retry=lambda attempt, delay, problem: None,
            sleep=self.delays.append,
        )

    def run(self):
        return self.executor.execute(PROMPT, ClaimAnalysis)

    def count_logged_requests(self):
        return len(self.log_path.read_text(encoding="utf-8").splitlines())


def test_recovers_after_temporary_errors_and_logs_every_attempt(tmp_path):
    setup = ExecutorSetup(tmp_path, OVERLOADED, OVERLOADED, GOOD_ANSWER)
    assert setup.run() == build_analysis()
    assert setup.count_logged_requests() == 3
    assert all(delay >= OVERLOADED.suggested_delay_seconds for delay in setup.delays)


def test_asks_again_without_delay_when_the_answer_is_invalid(tmp_path):
    setup = ExecutorSetup(tmp_path, BROKEN_ANSWER, AiAnswer(None, None, None), GOOD_ANSWER)
    assert setup.run() == build_analysis()
    assert setup.delays == [0, 0]


def test_stops_the_pipeline_when_the_service_stays_down(tmp_path):
    setup = ExecutorSetup(tmp_path, *[OVERLOADED] * MAX_ATTEMPTS)
    with pytest.raises(AiServiceUnavailableError):
        setup.run()
    assert setup.count_logged_requests() == MAX_ATTEMPTS


def test_gives_up_on_one_document_when_answers_stay_invalid(tmp_path):
    setup = ExecutorSetup(tmp_path, *[BROKEN_ANSWER] * MAX_ATTEMPTS)
    with pytest.raises(AnalysisFailedError):
        setup.run()
