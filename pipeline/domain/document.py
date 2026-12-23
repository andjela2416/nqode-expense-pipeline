from dataclasses import dataclass, field


@dataclass(frozen=True)
class Document:
    name: str
    content: bytes = field(repr=False)
    fingerprint: str


@dataclass(frozen=True)
class DocumentLibrary:
    documents: dict[str, Document]
    problems: dict[str, str]
