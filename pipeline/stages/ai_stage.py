from collections import deque

from pipeline.ai.errors import AnalysisFailedError
from pipeline.ai.expense_analyst import ExpenseAnalyst
from pipeline.domain.category import Category
from pipeline.domain.claim import Claim
from pipeline.domain.claim_result import ClaimResult
from pipeline.domain.decision import Decision
from pipeline.domain.document import Document, DocumentLibrary
from pipeline.outputs.console import PipelineConsole
from pipeline.outputs.results_file import ResultsFile
from pipeline.policy.claim_assessment import assess_claim
from pipeline.policy.expense_policy import ExpenseLimits


def process_queue(
    queue: deque[Claim],
    library: DocumentLibrary,
    analyst: ExpenseAnalyst,
    limits: ExpenseLimits,
    results_file: ResultsFile,
    console: PipelineConsole,
) -> None:
    total = len(queue)
    while queue:
        position = total - len(queue) + 1
        claim = queue.popleft()
        document = library.documents[claim.document_name]
        with console.show_analysis(position, total, claim):
            result = evaluate_claim(claim, document, analyst, limits)
        results_file.append(result)
        console.show_result(position, total, claim, result)


def evaluate_claim(
    claim: Claim, document: Document, analyst: ExpenseAnalyst, limits: ExpenseLimits
) -> ClaimResult:
    try:
        analysis = analyst.analyze_claim(claim, document)
    except AnalysisFailedError as error:
        return build_failed_result(claim, error)
    return assess_claim(claim, analysis, limits)


def build_failed_result(claim: Claim, error: AnalysisFailedError) -> ClaimResult:
    return ClaimResult(
        claim_id=claim.id,
        category=Category.OTHER,
        amount=claim.amount,
        decision=Decision.MANUAL_REVIEW,
        reasoning=f"{error}, so check the whole claim and its category by hand.",
    )
