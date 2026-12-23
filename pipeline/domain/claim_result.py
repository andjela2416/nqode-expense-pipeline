from dataclasses import dataclass
from decimal import Decimal

from pipeline.domain.category import Category
from pipeline.domain.decision import Decision


@dataclass(frozen=True)
class ClaimResult:
    claim_id: str
    category: Category
    amount: Decimal
    decision: Decision
    reasoning: str
