from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from pipeline.settings.paths import INSTRUCTIONS_PATH


class InstructionsName(StrEnum):
    CLAIM_ANALYSIS = "claim_analysis"
    DOCUMENT_CLASSIFICATION = "document_classification"


@dataclass(frozen=True)
class Instructions:
    version: str
    text: str


def load_latest_instructions(
    name: InstructionsName, folder: Path = INSTRUCTIONS_PATH
) -> Instructions:
    return load_instructions(name, find_latest_version(name, folder), folder)


def load_instructions(
    name: InstructionsName, version: int, folder: Path = INSTRUCTIONS_PATH
) -> Instructions:
    path = folder / name / f"v{version}.md"
    return Instructions(version=f"{name}/v{version}", text=path.read_text(encoding="utf-8"))


def find_latest_version(name: InstructionsName, folder: Path) -> int:
    return max(int(path.stem.removeprefix("v")) for path in (folder / name).glob("v*.md"))
