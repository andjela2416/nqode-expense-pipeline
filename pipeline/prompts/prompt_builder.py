import json
from dataclasses import dataclass

from pipeline.domain.claim import Claim
from pipeline.domain.document import Document
from pipeline.prompts.instructions_registry import InstructionsName, load_latest_instructions

POLICY_PLACEHOLDER = "{{expense_policy}}"


@dataclass(frozen=True)
class Prompt:
    version: str
    subject: str
    instructions: str
    parts: list[str | Document]


def build_claim_prompt(claim: Claim, document: Document, policy_text: str) -> Prompt:
    instructions = load_latest_instructions(InstructionsName.CLAIM_ANALYSIS)
    return Prompt(
        version=instructions.version,
        subject=f"claim {claim.id}",
        instructions=instructions.text.replace(POLICY_PLACEHOLDER, policy_text),
        parts=[f"Expense claim:\n{describe_claim(claim)}", "Attached document:", document],
    )


def build_classification_prompt(documents: list[Document]) -> Prompt:
    instructions = load_latest_instructions(InstructionsName.DOCUMENT_CLASSIFICATION)
    return Prompt(
        version=instructions.version,
        subject=", ".join(document.name for document in documents),
        instructions=instructions.text,
        parts=[part for document in documents for part in (f"Document {document.name}:", document)],
    )


def describe_claim(claim: Claim) -> str:
    # The claimed amount is left out so that the model reads the total from the document.
    details = {
        "id": claim.id,
        "submitted_date": claim.submitted_date.isoformat(),
        "description": claim.description,
        "document": claim.document_name,
    }
    return json.dumps(details, ensure_ascii=False, indent=2)
