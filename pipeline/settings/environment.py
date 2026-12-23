import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from pipeline.domain.errors import PipelineError
from pipeline.settings.models import ALLOWED_MODELS, DEFAULT_MODEL, ModelLimits
from pipeline.settings.paths import ENVIRONMENT_PATH

API_KEY_VARIABLE = "AI_API_KEY"
MODEL_VARIABLE = "AI_MODEL"


@dataclass(frozen=True)
class Environment:
    api_key: str = field(repr=False)
    model: str
    limits: ModelLimits


def load_environment() -> Environment:
    load_dotenv(ENVIRONMENT_PATH)
    model = read_model()
    return Environment(api_key=read_api_key(), model=model, limits=ALLOWED_MODELS[model])


def read_api_key() -> str:
    api_key = os.getenv(API_KEY_VARIABLE, "").strip()
    if not api_key:
        raise PipelineError(
            f"{API_KEY_VARIABLE} is not set. Copy .env.example to .env and enter your API key."
        )
    return api_key


def read_model() -> str:
    model = os.getenv(MODEL_VARIABLE, "").strip() or DEFAULT_MODEL
    if model not in ALLOWED_MODELS:
        raise PipelineError(
            f"Model '{model}' is not allowed. Choose one of: {', '.join(ALLOWED_MODELS)}."
        )
    return model
