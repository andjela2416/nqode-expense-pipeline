from collections import Counter
from contextlib import AbstractContextManager
from math import ceil
from pathlib import Path

from rich.console import Console
from rich.padding import Padding
from rich.text import Text

from pipeline.domain.claim import Claim
from pipeline.domain.claim_result import ClaimResult
from pipeline.domain.decision import Decision
from pipeline.domain.money import format_eur
from pipeline.settings.models import ModelLimits
from pipeline.settings.request_handling import MAX_CLAIM_ATTEMPTS

DECISION_STYLES = {
    Decision.APPROVED: "bold green",
    Decision.REJECTED: "bold red",
    Decision.MANUAL_REVIEW: "bold yellow",
}
REASON_INDENT = 8


class PipelineConsole:
    def __init__(self, console: Console | None = None):
        self._console = console or Console(highlight=False, markup=False, emoji=False)

    def show_start(self, claim_count: int, model: str, limits: ModelLimits, used: int) -> None:
        self._console.print(
            f"\n{claim_count} claims | {model} | {limits.paced_requests_per_minute} of "
            f"{limits.requests_per_minute} requests/min | "
            f"{limits.requests_per_day} requests/day | used today: {used}"
        )

    def show_requeue(self, claim: Claim, attempt: int, problem: str) -> None:
        self._console.print(
            f"Claim {claim.id} failed ({problem}), attempt {attempt} of {MAX_CLAIM_ATTEMPTS}. "
            "It goes back to the end of the queue.",
            style="yellow",
        )

    def show_resume(self, finished_count: int) -> None:
        self._console.print(f"Continuing the last run, {finished_count} claims are already done.")

    def show_static_findings(self, claims: list[Claim], reasons: dict[str, str]) -> None:
        self._console.print(f"\nStatic checks: {len(claims)} claims decided without AI")
        for claim in claims:
            self._console.print(build_claim_line(claim, Decision.MANUAL_REVIEW))
            self._show_reason(reasons[claim.id])

    def show_queue(self, claim_count: int, remaining_requests: int) -> None:
        self._console.print(f"\nAI queue: {claim_count} claims")
        if remaining_requests < claim_count:
            self._console.print(
                f"Only {remaining_requests} requests are left today. "
                "The remaining claims can be processed in the next run.",
                style="yellow",
            )

    def show_classification(self) -> AbstractContextManager:
        return self._console.status("Reading categories for the claims decided without AI")

    def show_analysis(self, position: int, total: int, claim: Claim) -> AbstractContextManager:
        return self._console.status(
            f"[{position}/{total}] Claim {claim.id}: reading {claim.document_name}"
        )

    def show_wait(self, seconds: float) -> None:
        self._console.print(
            f"Rate limit reached, next request in {ceil(seconds)} s", style="dim"
        )

    def show_retry(self, attempt: int, delay_seconds: float, problem: str) -> None:
        self._console.print(
            f"Attempt {attempt} failed ({problem}), trying again in {ceil(delay_seconds)} s",
            style="yellow",
        )

    def show_result(self, position: int, total: int, claim: Claim, result: ClaimResult) -> None:
        progress = f"[{position:>{len(str(total))}}/{total}] "
        details = f"{result.category:<14}{format_eur(result.amount):>12}"
        self._console.print(
            Text.assemble(progress, build_claim_line(claim, result.decision), details)
        )
        self._show_reason(result.reasoning)

    def show_summary(self, results: list[ClaimResult], path: Path, used: int) -> None:
        counts = Counter(result.decision for result in results)
        totals = " | ".join(f"{decision}: {counts[decision]}" for decision in Decision)
        self._console.print(f"\n{totals}")
        self._console.print(f"Results: {path}\nRequests used today: {used}")

    def show_error(self, message: str) -> None:
        self._console.print(f"\n{message}", style="bold red")

    def _show_reason(self, reason: str) -> None:
        self._console.print(Padding(Text(reason, style="dim"), (0, 0, 0, REASON_INDENT)))


def build_claim_line(claim: Claim, decision: Decision) -> Text:
    return Text.assemble(
        f"#{claim.id:<4}{claim.employee:<10}",
        (f"{decision:<15}", DECISION_STYLES[decision]),
    )
