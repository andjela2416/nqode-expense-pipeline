from decimal import Decimal

from pipeline.domain.document import Document, DocumentLibrary
from pipeline.static_checks.static_checker import run_static_checks
from tests.builders import build_claim


def build_library(fingerprints, problems=None):
    documents = {
        name: Document(name=name, content=b"", fingerprint=fingerprint)
        for name, fingerprint in fingerprints.items()
    }
    return DocumentLibrary(documents=documents, problems=problems or {})


def test_same_document_under_another_name_is_a_duplicate():
    claims = [
        build_claim(id="8", document_name="a.pdf"),
        build_claim(id="9", document_name="b.pdf"),
        build_claim(id="23", document_name="c.pdf"),
    ]
    reasons = run_static_checks(claims, build_library({"a.pdf": "x", "b.pdf": "y", "c.pdf": "x"}))
    assert reasons.keys() == {"8", "23"}
    assert "claim 23" in reasons["8"]
    assert "claim 8" in reasons["23"]


def test_negative_amount_is_a_credit_note():
    claims = [build_claim(id="15", amount=Decimal("-20.00")), build_claim(id="16")]
    assert run_static_checks(claims, build_library({})).keys() == {"15"}


def test_unreadable_document_is_reported():
    claims = [build_claim(id="5", document_name="lost.pdf")]
    library = build_library({}, problems={"lost.pdf": "lost.pdf is missing"})
    assert run_static_checks(claims, library)["5"].startswith("lost.pdf is missing")
