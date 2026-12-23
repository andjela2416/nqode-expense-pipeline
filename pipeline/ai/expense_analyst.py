from itertools import batched

from pipeline.ai.request_executor import RequestExecutor
from pipeline.domain.claim import Claim
from pipeline.domain.claim_analysis import ClaimAnalysis
from pipeline.domain.document import Document
from pipeline.domain.document_classification import (
    DocumentClassification,
    DocumentClassificationList,
)
from pipeline.prompts.prompt_builder import build_claim_prompt, build_classification_prompt
from pipeline.settings.request_handling import CLASSIFICATION_BATCH_SIZE


class ExpenseAnalyst:
    def __init__(self, executor: RequestExecutor, policy_text: str):
        self._executor = executor
        self._policy_text = policy_text

    def analyze_claim(self, claim: Claim, document: Document) -> ClaimAnalysis:
        prompt = build_claim_prompt(claim, document, self._policy_text)
        return self._executor.execute(prompt, ClaimAnalysis)

    def classify_documents(self, documents: list[Document]) -> list[DocumentClassification]:
        classifications = []
        for batch in batched(documents, CLASSIFICATION_BATCH_SIZE):
            prompt = build_classification_prompt(list(batch))
            answer = self._executor.execute(prompt, DocumentClassificationList)
            classifications.extend(answer.documents)
        return classifications
