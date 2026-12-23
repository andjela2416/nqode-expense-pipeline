from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Claim:
    id: str
    employee: str
    submitted_date: date
    amount: Decimal
    description: str
    document_name: str
