from decimal import Decimal

from pipeline.domain.document import Document
from pipeline.policy.expense_policy import load_expense_policy
from pipeline.prompts.instructions_registry import InstructionsName, load_latest_instructions
from pipeline.prompts.prompt_builder import build_claim_prompt
from tests.builders import build_claim

DOCUMENT = Document(name="document_1.pdf", content=b"", fingerprint="x")


def test_latest_version_is_chosen_by_number(tmp_path):
    folder = tmp_path / InstructionsName.CLAIM_ANALYSIS
    folder.mkdir()
    for version in (1, 2, 10):
        (folder / f"v{version}.md").write_text(f"text {version}", encoding="utf-8")
    instructions = load_latest_instructions(InstructionsName.CLAIM_ANALYSIS, tmp_path)
    assert instructions.version == "claim_analysis/v10"
    assert instructions.text == "text 10"


def test_prompt_contains_the_policy_and_the_document():
    policy_text = load_expense_policy().text
    prompt = build_claim_prompt(build_claim(), DOCUMENT, policy_text)
    assert policy_text in prompt.instructions
    assert "{{" not in prompt.instructions
    assert DOCUMENT in prompt.parts


def test_prompt_does_not_reveal_the_claimed_amount():
    prompt = build_claim_prompt(build_claim(amount=Decimal("987.65")), DOCUMENT, "")
    assert "987.65" not in str(prompt.parts)
