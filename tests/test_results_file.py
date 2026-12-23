from decimal import Decimal

import pytest

from pipeline.domain.category import Category
from pipeline.domain.claim_result import ClaimResult
from pipeline.domain.decision import Decision
from pipeline.domain.errors import PipelineError
from pipeline.outputs.results_file import ResultsFile, is_results_file
from pipeline.stages.resume import find_finished_ids
from tests.builders import build_claim

CLAIMS = [build_claim(id=claim_id) for claim_id in ("1", "2", "10")]


def build_result(claim_id):
    return ClaimResult(
        claim_id=claim_id,
        category=Category.MEAL,
        amount=Decimal("18"),
        decision=Decision.APPROVED,
        reasoning='Lunch for Đorđe, "daily menu".',
    )


@pytest.fixture
def path(tmp_path):
    return tmp_path / "results.csv"


def save(path, *claim_ids):
    results_file = ResultsFile(path)
    results_file.start_over()
    for claim_id in claim_ids:
        results_file.append(build_result(claim_id))
    return results_file


def test_every_result_is_saved_immediately(path):
    save(path, "2")
    assert path.read_text(encoding="utf-8").splitlines() == [
        "id,category,amount_eur,decision,reasoning",
        '2,meal,18.00,APPROVED,"Lunch for Đorđe, ""daily menu""."',
    ]


def test_old_results_stay_until_the_first_new_result(path):
    save(path, "1", "2")
    results_file = ResultsFile(path)
    results_file.start_over()
    assert len(ResultsFile(path).read()) == 2
    results_file.append(build_result("10"))
    assert [result.claim_id for result in ResultsFile(path).read()] == ["10"]


def test_results_are_sorted_in_the_order_of_claims(path):
    ordered = save(path, "10", "2", "1").sort_by_claims(CLAIMS)
    assert [result.claim_id for result in ordered] == ["1", "2", "10"]


def test_unfinished_run_continues_and_finished_run_starts_over(path):
    assert find_finished_ids(ResultsFile(path), CLAIMS) == set()
    assert find_finished_ids(save(path, "10", "2"), CLAIMS) == {"10", "2"}
    assert find_finished_ids(save(path, "10", "2", "1"), CLAIMS) == set()


def test_only_results_can_be_overwritten(tmp_path, path):
    other_file = tmp_path / "claims.csv"
    other_file.write_text("id,employee\n1,Ana\n", encoding="utf-8")
    assert not is_results_file(other_file)
    save(path, "1")
    assert is_results_file(path)


def test_damaged_results_are_reported(path):
    path.write_text("id,category,amount_eur,decision,reasoning\n1,meal\n", encoding="utf-8")
    with pytest.raises(PipelineError):
        ResultsFile(path).read()
