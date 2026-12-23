import pytest

from pipeline.domain.errors import DocumentError, PipelineError
from pipeline.inputs.claims_loader import load_claims
from pipeline.inputs.document_loader import load_document
from pipeline.inputs.path_prompts import ask_for_path, ask_for_paths, find_claims_problem
from pipeline.settings.paths import (
    DEFAULT_CLAIMS_PATH,
    DEFAULT_DOCUMENTS_PATH,
    DEFAULT_RESULTS_PATH,
)

HEADER = "id,employee,submitted_date,amount_eur,description,document\n"


def answer_with(monkeypatch, *answers):
    remaining = list(answers)
    monkeypatch.setattr("builtins.input", lambda _: remaining.pop(0))


def write_claims(folder, content):
    path = folder / "claims.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_enter_accepts_the_default_paths(monkeypatch):
    answer_with(monkeypatch, "", "", "")
    paths = ask_for_paths()
    assert paths.claims == DEFAULT_CLAIMS_PATH
    assert paths.documents == DEFAULT_DOCUMENTS_PATH
    assert paths.results == DEFAULT_RESULTS_PATH


def test_asks_again_when_the_file_does_not_exist(monkeypatch, tmp_path):
    path = write_claims(tmp_path, HEADER)
    answer_with(monkeypatch, "missing.csv", f'"{path}"')
    assert ask_for_path("Claims", DEFAULT_CLAIMS_PATH, find_claims_problem) == path


def test_loads_a_claim(tmp_path):
    path = write_claims(tmp_path, HEADER + '2,Đorđe,2026-12-12,480.5,"License, annual",a.pdf\n')
    (claim,) = load_claims(path)
    assert (claim.employee, str(claim.amount), claim.description) == (
        "Đorđe",
        "480.50",
        "License, annual",
    )


@pytest.mark.parametrize(
    "content",
    [
        "",
        HEADER,
        "id,employee\n1,Ana\n",
        HEADER + "1,Ana,2026-12-12,abc,Lunch,a.pdf\n",
        HEADER + "1,Ana,12.12.2026,10,Lunch,a.pdf\n",
        HEADER + "1,Ana,2026-12-12,NaN,Lunch,a.pdf\n",
        HEADER + "1,Ana,2026-12-12,10,Lunch,a.pdf\n" * 2,
    ],
)
def test_invalid_claims_file_is_reported(tmp_path, content):
    with pytest.raises(PipelineError):
        load_claims(write_claims(tmp_path, content))


@pytest.mark.parametrize("name", ["", "missing.pdf", "broken.pdf", "../claims.csv"])
def test_invalid_document_is_reported(tmp_path, name):
    documents = tmp_path / "documents"
    documents.mkdir()
    (documents / "broken.pdf").write_bytes(b"not a pdf")
    write_claims(tmp_path, HEADER)
    with pytest.raises(DocumentError):
        load_document(documents, name)
