from datetime import date
from decimal import Decimal

from pipeline.domain.category import Category
from pipeline.domain.claim import Claim
from pipeline.domain.claim_analysis import ClaimAnalysis, DocumentType, LineItem


def build_claim(**changes) -> Claim:
    values = {
        "id": "1",
        "employee": "Ana",
        "submitted_date": date(2026, 12, 8),
        "amount": Decimal("20.00"),
        "description": "Lunch during the workday",
        "document_name": "document_1.pdf",
    }
    return Claim(**(values | changes))


def build_item(**changes) -> LineItem:
    values = {
        "description": "Pasta",
        "amount": Decimal("20.00"),
        "category": Category.MEAL,
        "nights": None,
        "is_alcohol": False,
        "is_personal": False,
    }
    return LineItem(**(values | changes))


def build_analysis(items: list[LineItem] | None = None, **changes) -> ClaimAnalysis:
    line_items = items or [build_item()]
    values = {
        "vendor": "Bistro",
        "document_type": DocumentType.RECEIPT,
        "issued_at": "08 Dec 2026, 13:00",
        "currency": "EUR",
        "total_amount": sum(item.amount for item in line_items),
        "line_items": line_items,
        "transport_type": None,
        "client_name": None,
        "description_matches_document": True,
        "has_clear_business_purpose": True,
        "purpose_question": None,
        "summary": "Bistro receipt for lunch.",
    }
    return ClaimAnalysis(**(values | changes))
