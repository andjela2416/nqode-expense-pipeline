from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pipeline.outputs.results_file import is_results_file
from pipeline.settings.paths import (
    DEFAULT_CLAIMS_PATH,
    DEFAULT_DOCUMENTS_PATH,
    DEFAULT_RESULTS_PATH,
)


@dataclass(frozen=True)
class PipelinePaths:
    claims: Path
    documents: Path
    results: Path


def ask_for_paths() -> PipelinePaths:
    return PipelinePaths(
        claims=ask_for_path("Claims CSV file", DEFAULT_CLAIMS_PATH, find_claims_problem),
        documents=ask_for_path("Documents folder", DEFAULT_DOCUMENTS_PATH, find_documents_problem),
        results=ask_for_path("Results CSV file", DEFAULT_RESULTS_PATH, find_results_problem),
    )


def ask_for_path(
    label: str, default: Path, find_problem: Callable[[Path], str | None]
) -> Path:
    while True:
        answer = input(f"{label} [{shorten_path(default)}]: ").strip().strip('"')
        path = Path(answer).expanduser() if answer else default
        problem = find_problem(path)
        if problem is None:
            return path
        print(f"  {problem}")


def shorten_path(path: Path) -> Path:
    working_folder = Path.cwd()
    return path.relative_to(working_folder) if path.is_relative_to(working_folder) else path


def find_claims_problem(path: Path) -> str | None:
    return None if path.is_file() else f"File not found: {path}"


def find_documents_problem(path: Path) -> str | None:
    return None if path.is_dir() else f"Folder not found: {path}"


def find_results_problem(path: Path) -> str | None:
    if path.is_dir():
        return f"This is a folder, enter a file name: {path}"
    if not path.parent.is_dir():
        return f"Folder not found: {path.parent}"
    if path.exists() and not is_results_file(path):
        return f"This file already exists and does not contain pipeline results: {path}"
    return None
