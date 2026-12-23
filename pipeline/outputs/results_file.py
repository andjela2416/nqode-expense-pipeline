import csv
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pipeline.domain.category import Category
from pipeline.domain.claim import Claim
from pipeline.domain.claim_result import ClaimResult
from pipeline.domain.decision import Decision
from pipeline.domain.errors import PipelineError
from pipeline.domain.money import format_amount

RESULT_COLUMNS = ("id", "category", "amount_eur", "decision", "reasoning")


class ResultsFile:
    def __init__(self, path: Path):
        self._path = path
        self._has_header = path.exists()

    def read(self) -> list[ClaimResult]:
        if not self._path.exists():
            return []
        with self._path.open(encoding="utf-8-sig", newline="") as file:
            return [parse_result(row, self._path) for row in csv.DictReader(file)]

    def start_over(self) -> None:
        # The old file stays until the first new result is ready to replace it.
        self._has_header = False

    def append(self, result: ClaimResult) -> None:
        if not self._has_header:
            self._write_all([result])
            return
        with open_writer(self._path, "a") as writer:
            writer.writerow(build_row(result))

    def sort_by_claims(self, claims: list[Claim]) -> list[ClaimResult]:
        results = {result.claim_id: result for result in self.read()}
        ordered = [results[claim.id] for claim in claims]
        self._write_all(ordered)
        return ordered

    def _write_all(self, results: list[ClaimResult]) -> None:
        with open_writer(self._path, "w") as writer:
            writer.writerow(RESULT_COLUMNS)
            writer.writerows(build_row(result) for result in results)
        self._has_header = True


@contextmanager
def open_writer(path: Path, mode: str) -> Iterator:
    try:
        with path.open(mode, encoding="utf-8", newline="") as file:
            yield csv.writer(file, lineterminator="\n")
    except PermissionError as error:
        raise PipelineError(
            f"{path.name} cannot be written. Close it in other programs and run the pipeline again."
        ) from error


def is_results_file(path: Path) -> bool:
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as file:
        header = next(csv.reader(file), [])
    return not header or tuple(header) == RESULT_COLUMNS


def build_row(result: ClaimResult) -> tuple[str, ...]:
    return (
        result.claim_id,
        result.category,
        format_amount(result.amount),
        result.decision,
        result.reasoning,
    )


def parse_result(row: dict[str, str], path: Path) -> ClaimResult:
    try:
        return ClaimResult(
            claim_id=row["id"],
            category=Category(row["category"]),
            amount=Decimal(row["amount_eur"]),
            decision=Decision(row["decision"]),
            reasoning=row["reasoning"],
        )
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        raise PipelineError(f"{path.name} is damaged. Delete it to start over.") from error
