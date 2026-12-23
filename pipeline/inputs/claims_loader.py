import csv
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pipeline.domain.claim import Claim
from pipeline.domain.errors import PipelineError
from pipeline.domain.money import round_to_cents

CLAIM_COLUMNS = ("id", "employee", "submitted_date", "amount_eur", "description", "document")


def load_claims(path: Path) -> list[Claim]:
    claims = [parse_claim(row, line_number) for line_number, row in read_rows(path)]
    if not claims:
        raise PipelineError(f"{path.name} contains no claims.")
    ensure_unique_ids(claims)
    return claims


def read_rows(path: Path) -> list[tuple[int, dict[str, str]]]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            ensure_columns(reader.fieldnames or [])
            return [(reader.line_num, row) for row in reader]
    except UnicodeDecodeError as error:
        raise PipelineError(f"{path.name} is not saved as UTF-8.") from error
    except OSError as error:
        raise PipelineError(f"{path} cannot be read: {error.strerror}.") from error


def ensure_columns(columns: list[str]) -> None:
    missing = [column for column in CLAIM_COLUMNS if column not in columns]
    if missing:
        raise PipelineError(f"The claims file has no column: {', '.join(missing)}.")


def parse_claim(row: dict[str, str], line_number: int) -> Claim:
    values = {column: (row[column] or "").strip() for column in CLAIM_COLUMNS}
    if not values["id"]:
        raise PipelineError(f"Line {line_number} of the claims file has no id.")
    try:
        return Claim(
            id=values["id"],
            employee=values["employee"],
            submitted_date=date.fromisoformat(values["submitted_date"]),
            amount=parse_amount(values["amount_eur"]),
            description=values["description"],
            document_name=values["document"],
        )
    except (ValueError, InvalidOperation) as error:
        raise PipelineError(
            f"Line {line_number} of the claims file has an invalid date or amount."
        ) from error


def parse_amount(value: str) -> Decimal:
    amount = Decimal(value)
    if not amount.is_finite():
        raise ValueError(value)
    return round_to_cents(amount)


def ensure_unique_ids(claims: list[Claim]) -> None:
    counts = Counter(claim.id for claim in claims)
    repeated = [claim_id for claim_id, count in counts.items() if count > 1]
    if repeated:
        raise PipelineError(f"The claims file repeats these ids: {', '.join(repeated)}.")
