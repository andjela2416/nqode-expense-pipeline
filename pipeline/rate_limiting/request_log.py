from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError


class RequestRecord(BaseModel):
    sent_at: datetime
    model: str
    prompt_version: str
    subject: str
    attempt: int
    outcome: str
    duration_seconds: float
    input_tokens: int | None
    output_tokens: int | None
    answer: str | None


class RequestLog:
    def __init__(self, path: Path):
        self._path = path
        self._records = read_records(path)

    def add(self, record: RequestRecord) -> None:
        self._records.append(record)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as file:
            file.write(record.model_dump_json() + "\n")

    def find_sent_times(self, model: str, since: datetime) -> list[datetime]:
        return sorted(
            record.sent_at
            for record in self._records
            if record.model == model and record.sent_at >= since
        )


def read_records(path: Path) -> list[RequestRecord]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        return [record for line in file if (record := parse_record(line))]


def parse_record(line: str) -> RequestRecord | None:
    try:
        return RequestRecord.model_validate_json(line)
    except ValidationError:
        return None
