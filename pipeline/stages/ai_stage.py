from collections import Counter, deque

from pipeline.ai.errors import AiServiceUnavailableError, AnalysisFailedError
from pipeline.ai.expense_analyst import ExpenseAnalyst
from pipeline.domain.category import Category
from pipeline.domain.claim import Claim
from pipeline.domain.claim_result import ClaimResult
from pipeline.domain.decision import Decision
from pipeline.domain.document import Document, DocumentLibrary
from pipeline.domain.errors import PipelineError
from pipeline.outputs.console import PipelineConsole
from pipeline.outputs.results_file import ResultsFile
from pipeline.policy.claim_assessment import assess_claim
from pipeline.policy.expense_policy import ExpenseLimits
from pipeline.settings.request_handling import MAX_CLAIM_ATTEMPTS, MAX_OUTAGES_IN_A_ROW


def process_queue(
    queue: deque[Claim],
    library: DocumentLibrary,
    analyst: ExpenseAnalyst,
    limits: ExpenseLimits,
    results_file: ResultsFile,
    console: PipelineConsole,
) -> None:
    total = len(queue)
    attempts: Counter[str] = Counter()
    outages_in_a_row = 0
    while queue:
        position = total - len(queue) + 1
        claim = queue.popleft()
        attempts[claim.id] += 1
        try:
            with console.show_analysis(position, total, claim):
                document = library.documents[claim.document_name]
                result = evaluate_claim(claim, document, analyst, limits)
            outages_in_a_row = 0
        except Exception as error:
            outages_in_a_row = count_outages(error, outages_in_a_row)
            if must_stop(error, outages_in_a_row):
                raise
            reason = describe_failure(error)
            if attempts[claim.id] < MAX_CLAIM_ATTEMPTS:
                console.show_requeue(claim, attempts[claim.id], reason)
                queue.append(claim)
                continue
            result = build_failed_result(claim, reason)
        results_file.append(result)
        console.show_result(position, total, claim, result)


def evaluate_claim(
    claim: Claim, document: Document, analyst: ExpenseAnalyst, limits: ExpenseLimits
) -> ClaimResult:
    return assess_claim(claim, analyst.analyze_claim(claim, document), limits)


def count_outages(error: Exception, outages_in_a_row: int) -> int:
    return outages_in_a_row + 1 if isinstance(error, AiServiceUnavailableError) else 0


def must_stop(error: Exception, outages_in_a_row: int) -> bool:
    if isinstance(error, AiServiceUnavailableError):
        return outages_in_a_row >= MAX_OUTAGES_IN_A_ROW
    return isinstance(error, PipelineError)


def describe_failure(error: Exception) -> str:
    if isinstance(error, AnalysisFailedError):
        return str(error)
    if isinstance(error, AiServiceUnavailableError):
        return "The AI service did not answer"
    return f"The analysis failed with an unexpected error ({type(error).__name__})"


def build_failed_result(claim: Claim, reason: str) -> ClaimResult:
    return ClaimResult(
        claim_id=claim.id,
        category=Category.OTHER,
        amount=claim.amount,
        decision=Decision.MANUAL_REVIEW,
        reasoning=f"{reason}, so check the whole claim and its category by hand.",
    )
