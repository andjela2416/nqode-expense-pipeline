class PipelineError(Exception):
    """Stops the pipeline with a message for the user."""


class DailyQuotaExceededError(PipelineError):
    pass


class DocumentError(Exception):
    pass
