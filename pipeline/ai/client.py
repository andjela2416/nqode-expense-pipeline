from dataclasses import dataclass
from json import JSONDecodeError

import httpx2
from google import genai
from google.genai import types
from google.genai.errors import APIError, UnknownApiResponseError
from pydantic import BaseModel

from pipeline.ai.error_translation import translate_api_error
from pipeline.ai.errors import TemporaryAiError
from pipeline.domain.document import Document
from pipeline.prompts.prompt_builder import Prompt
from pipeline.settings.request_handling import REQUEST_TIMEOUT_SECONDS

CONNECTION_ERRORS = (httpx2.TransportError, JSONDecodeError, UnknownApiResponseError)


@dataclass(frozen=True)
class AiAnswer:
    text: str | None
    input_tokens: int | None
    output_tokens: int | None


class GeminiClient:
    def __init__(self, api_key: str, model: str, base_url: str | None = None):
        self._model = model
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                base_url=base_url,
                timeout=REQUEST_TIMEOUT_SECONDS * 1000,
                # Hidden SDK retries would not appear in the request log.
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )

    def generate(self, prompt: Prompt, answer_type: type[BaseModel]) -> AiAnswer:
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=[build_part(part) for part in prompt.parts],
                config=types.GenerateContentConfig(
                    system_instruction=prompt.instructions,
                    response_mime_type="application/json",
                    response_schema=answer_type,
                ),
            )
        except APIError as error:
            raise translate_api_error(error) from error
        except CONNECTION_ERRORS as error:
            raise TemporaryAiError(f"network problem, {type(error).__name__}") from error
        return build_answer(response)


def build_part(part: str | Document) -> types.Part:
    if isinstance(part, Document):
        return types.Part.from_bytes(data=part.content, mime_type="application/pdf")
    return types.Part.from_text(text=part)


def build_answer(response: types.GenerateContentResponse) -> AiAnswer:
    usage = response.usage_metadata
    return AiAnswer(
        text=response.text,
        input_tokens=usage.prompt_token_count if usage else None,
        output_tokens=usage.candidates_token_count if usage else None,
    )
