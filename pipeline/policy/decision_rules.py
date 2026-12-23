from collections.abc import Iterable

from pipeline.domain.decision import Decision
from pipeline.policy.approval_reasons import describe_approval
from pipeline.policy.category_rules import CATEGORY_RULES
from pipeline.policy.claim_facts import ClaimFacts
from pipeline.policy.claim_rules import CLAIM_RULES
from pipeline.policy.precondition_rules import PRECONDITION_RULES
from pipeline.policy.rule_outcome import PolicyRule, RuleOutcome

DECISIONS_BY_STRICTNESS = (Decision.REJECTED, Decision.MANUAL_REVIEW)


def determine_decision(facts: ClaimFacts) -> RuleOutcome:
    return (
        next(iter(apply_rules(PRECONDITION_RULES, facts)), None)
        or pick_strictest(apply_rules(CLAIM_RULES + CATEGORY_RULES, facts))
        or RuleOutcome(Decision.APPROVED, describe_approval(facts))
    )


def apply_rules(rules: Iterable[PolicyRule], facts: ClaimFacts) -> list[RuleOutcome]:
    return [outcome for rule in rules if (outcome := rule(facts))]


def pick_strictest(outcomes: list[RuleOutcome]) -> RuleOutcome | None:
    for decision in DECISIONS_BY_STRICTNESS:
        reasons = [outcome.reason for outcome in outcomes if outcome.decision == decision]
        if reasons:
            return RuleOutcome(decision, " ".join(reasons))
    return None
