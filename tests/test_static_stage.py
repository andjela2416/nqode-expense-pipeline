from pipeline.domain.decision import Decision
from pipeline.domain.document import Document, DocumentLibrary
from pipeline.outputs.results_file import ResultsFile
from pipeline.stages.static_stage import process_static_claims
from tests.builders import build_claim


class BrokenAnalyst:
    def classify_documents(self, documents):
        raise RuntimeError("unexpected")


def test_unexpected_classification_error_still_gives_a_result(tmp_path):
    claim = build_claim(id="8")
    document = Document(name=claim.document_name, content=b"", fingerprint="x")
    library = DocumentLibrary(documents={document.name: document}, problems={})
    results_file = ResultsFile(tmp_path / "results.csv")
    process_static_claims([claim], {"8": "Duplicate."}, library, BrokenAnalyst(), results_file)
    (result,) = results_file.read()
    assert result.decision == Decision.MANUAL_REVIEW
    assert result.reasoning == "Duplicate. The category could not be determined."
