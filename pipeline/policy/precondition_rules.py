from decimal import Decimal

from pipeline.domain.claim_analysis import DocumentType
from pipeline.domain.money import format_eur
from pipeline.policy.claim_facts import ClaimFacts
from pipeline.policy.rule_outcome import PolicyRule, RuleOutcome, send_to_review
from pipeline.static_checks.credit_notes import CREDIT_NOTE_REASON


def check_credit_note(facts: ClaimFacts) -> RuleOutcome | None:
    is_credit_note = facts.analysis.document_type == DocumentType.CREDIT_NOTE
    if is_credit_note or facts.analysis.total_amount < 0:
        return send_to_review(CREDIT_NOTE_REASON)
    return None


def check_currency(facts: ClaimFacts) -> RuleOutcome | None:
    if facts.is_in_eur:
        return None
    return send_to_review(
        f"The document is in {facts.analysis.currency}, "
        "so check the exchange rate and the amount in EUR."
    )


def check_line_item_sum(facts: ClaimFacts) -> RuleOutcome | None:
    line_item_sum = sum((item.amount for item in facts.analysis.line_items), Decimal())
    if line_item_sum == facts.analysis.total_amount:
        return None
    return send_to_review(
        f"The items add up to {format_eur(line_item_sum)} but the total is "
        f"{format_eur(facts.analysis.total_amount)}, so check the amounts on the document."
    )


PRECONDITION_RULES: tuple[PolicyRule, ...] = (
    check_credit_note,
    check_currency,
    check_line_item_sum,
)
