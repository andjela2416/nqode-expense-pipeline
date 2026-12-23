from pipeline.domain.claim import Claim
from pipeline.domain.document import DocumentLibrary
from pipeline.static_checks.credit_notes import find_credit_notes
from pipeline.static_checks.duplicates import find_duplicates
from pipeline.static_checks.unreadable_documents import find_unreadable_documents


def run_static_checks(claims: list[Claim], library: DocumentLibrary) -> dict[str, str]:
    return (
        find_credit_notes(claims)
        | find_duplicates(claims, library.documents)
        | find_unreadable_documents(claims, library.problems)
    )
