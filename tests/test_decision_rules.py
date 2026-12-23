from decimal import Decimal

import pytest

from pipeline.domain.category import Category
from pipeline.domain.claim_analysis import DocumentType, TransportType
from pipeline.domain.decision import Decision
from pipeline.policy.claim_assessment import assess_claim
from pipeline.policy.expense_policy import load_expense_policy
from tests.builders import build_analysis, build_claim, build_item

LIMITS = load_expense_policy().limits


def assess(items, claim_amount=None, **analysis_changes):
    analysis = build_analysis(items, **analysis_changes)
    amount = analysis.total_amount if claim_amount is None else Decimal(claim_amount)
    return assess_claim(build_claim(amount=amount), analysis, LIMITS)


@pytest.mark.parametrize(
    ("amount", "client_name", "decision"),
    [
        ("30.00", None, Decision.APPROVED),
        ("30.01", None, Decision.REJECTED),
        ("80.00", "Omega Ltd", Decision.APPROVED),
        ("80.01", "Omega Ltd", Decision.REJECTED),
    ],
)
def test_meal_limit(amount, client_name, decision):
    result = assess([build_item(amount=amount)], client_name=client_name)
    assert result.decision == decision


@pytest.mark.parametrize(
    ("amount", "nights", "decision"),
    [
        ("120.00", 1, Decision.APPROVED),
        ("240.00", 2, Decision.APPROVED),
        ("300.00", 2, Decision.REJECTED),
        ("120.00", None, Decision.APPROVED),
        ("300.00", None, Decision.MANUAL_REVIEW),
    ],
)
def test_accommodation_limit_per_night(amount, nights, decision):
    room = build_item(category=Category.ACCOMMODATION, amount=amount, nights=nights)
    assert assess([room]).decision == decision


def test_every_night_has_to_be_within_the_limit():
    rooms = [
        build_item(category=Category.ACCOMMODATION, amount=amount, nights=1)
        for amount in ("80.00", "150.00")
    ]
    assert assess(rooms).decision == Decision.REJECTED


def test_hotel_invoice_with_dinner_and_parking_is_checked_by_category():
    result = assess(
        [
            build_item(category=Category.ACCOMMODATION, amount="110.00", nights=1),
            build_item(category=Category.MEAL, amount="20.00"),
            build_item(category=Category.TRANSPORT, amount="10.00"),
        ]
    )
    assert result.decision == Decision.APPROVED
    assert result.category == Category.ACCOMMODATION
    assert result.amount == Decimal("140.00")


@pytest.mark.parametrize(
    ("amount", "decision"),
    [("200.00", Decision.APPROVED), ("200.01", Decision.MANUAL_REVIEW)],
)
def test_automatic_approval_limit(amount, decision):
    assert assess([build_item(category=Category.SOFTWARE, amount=amount)]).decision == decision


def test_automatic_approval_limit_covers_equipment_and_software_together():
    result = assess(
        [
            build_item(category=Category.EQUIPMENT, amount="150.00"),
            build_item(category=Category.SOFTWARE, amount="100.00"),
        ]
    )
    assert result.decision == Decision.MANUAL_REVIEW
    assert result.category == Category.EQUIPMENT


def test_alcohol_is_rejected_and_named():
    result = assess([build_item(description="Draft beer", is_alcohol=True)])
    assert result.decision == Decision.REJECTED
    assert "Draft beer" in result.reasoning


def test_personal_item_is_rejected():
    game = build_item(category=Category.EQUIPMENT, is_personal=True)
    assert assess([game]).decision == Decision.REJECTED


def test_amount_mismatch_is_rejected_with_the_document_amount():
    ticket = build_item(category=Category.TRANSPORT, amount="10.00")
    result = assess([ticket], claim_amount="30.00", transport_type=TransportType.PUBLIC)
    assert result.decision == Decision.REJECTED
    assert result.amount == Decimal("10.00")


def test_unclear_purpose_goes_to_review_with_a_question():
    result = assess(
        [build_item(category=Category.TRANSPORT)],
        transport_type=TransportType.TAXI,
        has_clear_business_purpose=False,
        purpose_question="who was met at 03:10.",
    )
    assert result.decision == Decision.MANUAL_REVIEW
    assert result.reasoning.endswith("so check who was met at 03:10.")


def test_public_transport_does_not_need_a_stated_purpose():
    result = assess(
        [build_item(category=Category.TRANSPORT)],
        transport_type=TransportType.PUBLIC,
        has_clear_business_purpose=False,
    )
    assert result.decision == Decision.APPROVED


def test_wrong_document_goes_to_review():
    assert assess(None, description_matches_document=False).decision == Decision.MANUAL_REVIEW


def test_credit_note_goes_to_review_even_when_the_claim_is_positive():
    refund = build_item(category=Category.EQUIPMENT, amount="-20.00")
    result = assess([refund], claim_amount="20.00", document_type=DocumentType.CREDIT_NOTE)
    assert result.decision == Decision.MANUAL_REVIEW


def test_foreign_currency_goes_to_review_with_the_claimed_amount():
    result = assess([build_item(amount="2340.00")], claim_amount="20.00", currency="RSD")
    assert result.decision == Decision.MANUAL_REVIEW
    assert result.amount == Decimal("20.00")


def test_items_that_do_not_add_up_go_to_review():
    result = assess([build_item(amount="10.00")], total_amount=Decimal("20.00"))
    assert result.decision == Decision.MANUAL_REVIEW


def test_rejection_is_stronger_than_review():
    drinks = build_item(category=Category.OTHER, amount="250.00", is_alcohol=True)
    assert assess([drinks]).decision == Decision.REJECTED
