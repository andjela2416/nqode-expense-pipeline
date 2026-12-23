from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import AfterValidator, WithJsonSchema

CENT = Decimal("0.01")


def round_to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def format_amount(amount: Decimal) -> str:
    return f"{round_to_cents(amount):.2f}"


def format_eur(amount: Decimal) -> str:
    return f"{format_amount(amount)} EUR"


Money = Annotated[Decimal, AfterValidator(round_to_cents), WithJsonSchema({"type": "number"})]
