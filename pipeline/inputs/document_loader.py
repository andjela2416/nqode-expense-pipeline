from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from pipeline.domain.claim import Claim
from pipeline.domain.document import Document, DocumentLibrary
from pipeline.domain.errors import DocumentError


def load_documents(folder: Path, claims: list[Claim]) -> DocumentLibrary:
    library = DocumentLibrary(documents={}, problems={})
    for name in dict.fromkeys(claim.document_name for claim in claims):
        try:
            library.documents[name] = load_document(folder, name)
        except DocumentError as error:
            library.problems[name] = str(error)
    return library


def load_document(folder: Path, name: str) -> Document:
    if not name or Path(name).name != name:
        raise DocumentError("The claim does not name a valid document")
    path = folder / name
    if not path.is_file():
        raise DocumentError(f"{name} is missing from the documents folder")
    content = path.read_bytes()
    return Document(name=name, content=content, fingerprint=create_fingerprint(name, content))


def create_fingerprint(name: str, content: bytes) -> str:
    text = " ".join(extract_text(name, content).split())
    return sha256(text.encode() or content).hexdigest()


def extract_text(name: str, content: bytes) -> str:
    try:
        return "\n".join(page.extract_text() for page in PdfReader(BytesIO(content)).pages)
    except Exception as error:
        raise DocumentError(f"{name} cannot be opened as a PDF") from error
