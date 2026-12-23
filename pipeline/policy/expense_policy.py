import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from pipeline.domain.errors import PipelineError
from pipeline.settings.paths import EXPENSE_POLICY_PATH


@dataclass(frozen=True)
class ExpenseLimits:
    meal: Decimal
    client_meal: Decimal
    accommodation_per_night: Decimal
    automatic_approval: Decimal


@dataclass(frozen=True)
class ExpensePolicy:
    limits: ExpenseLimits
    text: str


def load_expense_policy(path: Path = EXPENSE_POLICY_PATH) -> ExpensePolicy:
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
        limits = {name: Decimal(value) for name, value in content["limits"].items()}
        return ExpensePolicy(
            limits=ExpenseLimits(**limits),
            text=content["rules"]["text"].strip().format(**limits),
        )
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as error:
        raise PipelineError(f"The expense policy {path.name} cannot be loaded: {error}") from error
