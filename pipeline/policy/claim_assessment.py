from pipeline.domain.claim import Claim
from pipeline.domain.claim_analysis import ClaimAnalysis
from pipeline.domain.claim_result import ClaimResult
from pipeline.policy.claim_facts import ClaimFacts
from pipeline.policy.decision_rules import determine_decision
from pipeline.policy.expense_policy import ExpenseLimits


def assess_claim(claim: Claim, analysis: ClaimAnalysis, limits: ExpenseLimits) -> ClaimResult:
    facts = ClaimFacts(claim=claim, analysis=analysis, limits=limits)
    outcome = determine_decision(facts)
    return ClaimResult(
        claim_id=claim.id,
        category=facts.category,
        amount=analysis.total_amount if facts.is_in_eur else claim.amount,
        decision=outcome.decision,
        reasoning=f"{analysis.summary} {outcome.reason}",
    )
