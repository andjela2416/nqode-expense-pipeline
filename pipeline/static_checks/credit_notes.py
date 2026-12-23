from pipeline.domain.claim import Claim

CREDIT_NOTE_REASON = (
    "This is a credit note, so check which earlier claim it refers to "
    "and whether that claim was already reimbursed."
)


def find_credit_notes(claims: list[Claim]) -> dict[str, str]:
    return {claim.id: CREDIT_NOTE_REASON for claim in claims if claim.amount < 0}
