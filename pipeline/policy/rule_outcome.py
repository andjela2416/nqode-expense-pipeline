from collections.abc import Callable
from dataclasses import dataclass

from pipeline.domain.decision import Decision
from pipeline.policy.claim_facts import ClaimFacts


@dataclass(frozen=True)
class RuleOutcome:
    decision: Decision
    reason: str


PolicyRule = Callable[[ClaimFacts], RuleOutcome | None]


def reject(reason: str) -> RuleOutcome:
    return RuleOutcome(Decision.REJECTED, reason)


def send_to_review(reason: str) -> RuleOutcome:
    return RuleOutcome(Decision.MANUAL_REVIEW, reason)
