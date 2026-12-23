from pydantic import BaseModel

from pipeline.domain.category import Category
from pipeline.domain.money import Money


class DocumentClassification(BaseModel):
    document: str
    category: Category
    total_amount: Money
    summary: str


class DocumentClassificationList(BaseModel):
    documents: list[DocumentClassification]
