from pydantic import BaseModel, ValidationError

from pipeline.ai.errors import InvalidAnswerError


def parse_answer[AnswerT: BaseModel](text: str | None, answer_type: type[AnswerT]) -> AnswerT:
    if not text:
        raise InvalidAnswerError("empty answer")
    try:
        return answer_type.model_validate_json(text)
    except ValidationError as error:
        raise InvalidAnswerError(f"answer with {error.error_count()} invalid fields") from error
