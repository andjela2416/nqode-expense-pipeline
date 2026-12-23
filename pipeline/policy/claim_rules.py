from pipeline.domain.money import format_eur
from pipeline.policy.claim_facts import ClaimFacts
from pipeline.policy.rule_outcome import PolicyRule, RuleOutcome, reject, send_to_review

DEFAULT_PURPOSE_QUESTION = "what this expense was for"


def check_amount(facts: ClaimFacts) -> RuleOutcome | None:
    if facts.claim.amount == facts.analysis.total_amount:
        return None
    return reject(
        f"The claim asks for {format_eur(facts.claim.amount)} "
        f"but the document shows {format_eur(facts.analysis.total_amount)}."
    )


def check_alcohol(facts: ClaimFacts) -> RuleOutcome | None:
    names = [item.description for item in facts.analysis.line_items if item.is_alcohol]
    return reject(f"Alcohol is not reimbursed ({', '.join(names)}).") if names else None


def check_personal_items(facts: ClaimFacts) -> RuleOutcome | None:
    names = [item.description for item in facts.analysis.line_items if item.is_personal]
    if not names or facts.is_public_transport:
        return None
    return reject(f"Personal expenses are not reimbursed ({', '.join(names)}).")


def check_description(facts: ClaimFacts) -> RuleOutcome | None:
    if facts.analysis.description_matches_document:
        return None
    return send_to_review(
        "The document does not match the claim description, "
        "so check that the right document was attached."
    )


def check_business_purpose(facts: ClaimFacts) -> RuleOutcome | None:
    if facts.analysis.has_clear_business_purpose or facts.is_public_transport:
        return None
    question = facts.analysis.purpose_question or DEFAULT_PURPOSE_QUESTION
    return send_to_review(
        f"The business purpose is not clear, so check {clean_question(question)}."
    )


def clean_question(question: str) -> str:
    return question.strip().removeprefix("Check ").rstrip(".?")


CLAIM_RULES: tuple[PolicyRule, ...] = (
    check_amount,
    check_alcohol,
    check_personal_items,
    check_description,
    check_business_purpose,
)
