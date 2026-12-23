from pipeline.domain.claim import Claim


def find_unreadable_documents(claims: list[Claim], problems: dict[str, str]) -> dict[str, str]:
    return {
        claim.id: f"{problems[claim.document_name]}, so ask the employee to attach it again."
        for claim in claims
        if claim.document_name in problems
    }
