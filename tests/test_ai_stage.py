from collections import deque
from io import StringIO

import pytest
from rich.console import Console

from pipeline.ai.errors import AiConfigurationError, AiServiceUnavailableError, AnalysisFailedError
from pipeline.domain.decision import Decision
from pipeline.domain.document import Document, DocumentLibrary
from pipeline.outputs.console import PipelineConsole
from pipeline.outputs.results_file import ResultsFile
from pipeline.policy.expense_policy import load_expense_policy
from pipeline.settings.request_handling import MAX_CLAIM_ATTEMPTS, MAX_OUTAGES_IN_A_ROW
from pipeline.stages.ai_stage import process_queue
from tests.builders import build_analysis, build_claim

LIMITS = load_expense_policy().limits
DOCUMENT = Document(name="document_1.pdf", content=b"", fingerprint="x")
BAD_ANSWER = AnalysisFailedError("The AI could not analyze the document")
OUTAGE = AiServiceUnavailableError("The AI service did not answer")


class FakeAnalyst:
    def __init__(self, failures):
        self._failures = {claim_id: list(errors) for claim_id, errors in failures.items()}
        self.calls = []

    def analyze_claim(self, claim, document):
        self.calls.append(claim.id)
        errors = self._failures.get(claim.id)
        if errors:
            raise errors.pop(0)
        return build_analysis()


class QueueSetup:
    def __init__(self, path, claim_ids, failures):
        self.analyst = FakeAnalyst(failures)
        self._queue = deque(build_claim(id=claim_id) for claim_id in claim_ids)
        self._results_file = ResultsFile(path / "results.csv")

    def run(self):
        library = DocumentLibrary(documents={DOCUMENT.name: DOCUMENT}, problems={})
        console = PipelineConsole(Console(file=StringIO()))
        process_queue(self._queue, library, self.analyst, LIMITS, self._results_file, console)

    def read_results(self):
        return {result.claim_id: result for result in self._results_file.read()}


def test_failed_claim_goes_to_the_end_of_the_queue_and_is_tried_again(tmp_path):
    setup = QueueSetup(tmp_path, ["1", "2"], {"1": [BAD_ANSWER]})
    setup.run()
    assert setup.analyst.calls == ["1", "2", "1"]
    assert [result.decision for result in setup.read_results().values()] == [Decision.APPROVED] * 2


def test_claim_goes_to_review_after_the_last_attempt(tmp_path):
    setup = QueueSetup(tmp_path, ["1", "2"], {"1": [BAD_ANSWER] * MAX_CLAIM_ATTEMPTS})
    setup.run()
    results = setup.read_results()
    assert setup.analyst.calls.count("1") == MAX_CLAIM_ATTEMPTS
    assert results["1"].decision == Decision.MANUAL_REVIEW
    assert results["1"].reasoning.endswith("so check the whole claim and its category by hand.")
    assert results["2"].decision == Decision.APPROVED


def test_unexpected_error_does_not_stop_the_run(tmp_path):
    setup = QueueSetup(tmp_path, ["1", "2"], {"1": [KeyError("total")] * MAX_CLAIM_ATTEMPTS})
    setup.run()
    results = setup.read_results()
    assert results["1"].decision == Decision.MANUAL_REVIEW
    assert "unexpected error (KeyError)" in results["1"].reasoning
    assert results["2"].decision == Decision.APPROVED


def test_single_outage_is_tried_again_later(tmp_path):
    setup = QueueSetup(tmp_path, ["1", "2"], {"1": [OUTAGE]})
    setup.run()
    assert setup.analyst.calls == ["1", "2", "1"]
    assert [result.decision for result in setup.read_results().values()] == [Decision.APPROVED] * 2


def test_pipeline_stops_when_the_service_stays_down(tmp_path):
    failures = {claim_id: [OUTAGE] * MAX_CLAIM_ATTEMPTS for claim_id in ("2", "3", "4", "5")}
    setup = QueueSetup(tmp_path, ["1", "2", "3", "4", "5"], failures)
    with pytest.raises(AiServiceUnavailableError):
        setup.run()
    assert len(setup.analyst.calls) == 1 + MAX_OUTAGES_IN_A_ROW
    assert set(setup.read_results()) == {"1"}


def test_wrong_configuration_stops_the_run_at_once(tmp_path):
    setup = QueueSetup(tmp_path, ["1", "2"], {"1": [AiConfigurationError("wrong key")]})
    with pytest.raises(AiConfigurationError):
        setup.run()
    assert setup.analyst.calls == ["1"]
