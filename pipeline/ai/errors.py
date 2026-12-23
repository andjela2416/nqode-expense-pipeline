from pipeline.domain.errors import PipelineError


class AiConfigurationError(PipelineError):
    pass


class AiServiceUnavailableError(PipelineError):
    pass


class AnalysisFailedError(Exception):
    """One document could not be analyzed; the pipeline continues with the next one."""


class TemporaryAiError(Exception):
    def __init__(
        self,
        message: str,
        suggested_delay_seconds: float = 0,
        is_document_related: bool = False,
    ):
        super().__init__(message)
        self.suggested_delay_seconds = suggested_delay_seconds
        self.is_document_related = is_document_related


class InvalidAnswerError(TemporaryAiError):
    def __init__(self, message: str):
        super().__init__(message, is_document_related=True)
