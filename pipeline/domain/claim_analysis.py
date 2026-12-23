from enum import StrEnum

from pydantic import BaseModel, Field

from pipeline.domain.category import Category
from pipeline.domain.money import Money


class DocumentType(StrEnum):
    INVOICE = "invoice"
    RECEIPT = "receipt"
    TICKET = "ticket"
    CREDIT_NOTE = "credit_note"
    OTHER = "other"


class TransportType(StrEnum):
    PUBLIC = "public"
    TAXI = "taxi"
    OTHER = "other"


class LineItem(BaseModel):
    description: str
    amount: Money
    category: Category
    nights: int | None
    is_alcohol: bool
    is_personal: bool


class ClaimAnalysis(BaseModel):
    vendor: str
    document_type: DocumentType
    issued_at: str
    currency: str
    total_amount: Money
    line_items: list[LineItem] = Field(min_length=1)
    transport_type: TransportType | None
    client_name: str | None
    description_matches_document: bool
    has_clear_business_purpose: bool
    purpose_question: str | None
    summary: str
