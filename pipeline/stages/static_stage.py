from pipeline.ai.expense_analyst import ExpenseAnalyst
from pipeline.domain.category import Category
from pipeline.domain.claim import Claim
from pipeline.domain.claim_result import ClaimResult
from pipeline.domain.decision import Decision
from pipeline.domain.document import Document, DocumentLibrary
from pipeline.domain.document_classification import DocumentClassification
from pipeline.domain.errors import PipelineError
from pipeline.outputs.results_file import ResultsFile


def process_static_claims(
    claims: list[Claim],
    reasons: dict[str, str],
    library: DocumentLibrary,
    analyst: ExpenseAnalyst,
    results_file: ResultsFile,
) -> None:
    classifications = classify_claims(claims, library, analyst)
    for claim in claims:
        result = build_static_result(claim, reasons[claim.id], classifications.get(claim.id))
        results_file.append(result)


def classify_claims(
    claims: list[Claim], library: DocumentLibrary, analyst: ExpenseAnalyst
) -> dict[str, DocumentClassification]:
    documents = {
        claim.id: library.documents[claim.document_name]
        for claim in claims
        if claim.document_name in library.documents
    }
    classifications = classify_unique_documents(list(documents.values()), analyst)
    return {
        claim_id: classifications[document.fingerprint]
        for claim_id, document in documents.items()
        if document.fingerprint in classifications
    }


def classify_unique_documents(
    documents: list[Document], analyst: ExpenseAnalyst
) -> dict[str, DocumentClassification]:
    unique_documents = {document.fingerprint: document for document in documents}
    fingerprints = {document.name: key for key, document in unique_documents.items()}
    try:
        classifications = analyst.classify_documents(list(unique_documents.values()))
    except PipelineError:
        raise
    except Exception:
        return {}
    return {
        fingerprints[classification.document]: classification
        for classification in classifications
        if classification.document in fingerprints
    }


def build_static_result(
    claim: Claim, reason: str, classification: DocumentClassification | None
) -> ClaimResult:
    if classification is None:
        return ClaimResult(
            claim_id=claim.id,
            category=Category.OTHER,
            amount=claim.amount,
            decision=Decision.MANUAL_REVIEW,
            reasoning=f"{reason} The category could not be determined.",
        )
    return ClaimResult(
        claim_id=claim.id,
        category=classification.category,
        amount=classification.total_amount,
        decision=Decision.MANUAL_REVIEW,
        reasoning=f"{classification.summary} {reason}",
    )
