from dataclasses import dataclass
from decimal import Decimal

from pipeline.domain.category import Category
from pipeline.domain.claim import Claim
from pipeline.domain.claim_analysis import ClaimAnalysis, TransportType
from pipeline.policy.category_selection import determine_category, sum_by_category
from pipeline.policy.expense_policy import ExpenseLimits

EUR = "EUR"


@dataclass(frozen=True)
class ClaimFacts:
    claim: Claim
    analysis: ClaimAnalysis
    limits: ExpenseLimits

    @property
    def category(self) -> Category:
        return determine_category(self.analysis.line_items)

    @property
    def is_in_eur(self) -> bool:
        return self.analysis.currency.strip().upper() == EUR

    @property
    def is_public_transport(self) -> bool:
        return (
            self.category == Category.TRANSPORT
            and self.analysis.transport_type == TransportType.PUBLIC
        )

    def sum_categories(self, categories: frozenset[Category]) -> Decimal:
        totals = sum_by_category(self.analysis.line_items)
        return sum((totals[category] for category in categories), Decimal())
