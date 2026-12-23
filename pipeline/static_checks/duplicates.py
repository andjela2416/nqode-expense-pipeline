from collections import defaultdict

from pipeline.domain.claim import Claim
from pipeline.domain.document import Document


def find_duplicates(claims: list[Claim], documents: dict[str, Document]) -> dict[str, str]:
    return {
        claim.id: describe_duplicate(claim, group)
        for group in group_by_document(claims, documents)
        if len(group) > 1
        for claim in group
    }


def group_by_document(
    claims: list[Claim], documents: dict[str, Document]
) -> list[list[Claim]]:
    groups = defaultdict(list)
    for claim in claims:
        if claim.document_name in documents:
            groups[documents[claim.document_name].fingerprint].append(claim)
    return list(groups.values())


def describe_duplicate(claim: Claim, group: list[Claim]) -> str:
    other_ids = [other.id for other in group if other.id != claim.id]
    label = "claim" if len(other_ids) == 1 else "claims"
    return (
        f"The same document was also submitted in {label} {', '.join(other_ids)}, "
        "so check which claim is valid and reimburse it only once."
    )
