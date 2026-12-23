from pipeline.ai.client import GeminiClient
from pipeline.ai.expense_analyst import ExpenseAnalyst
from pipeline.ai.request_executor import RequestExecutor
from pipeline.outputs.console import PipelineConsole
from pipeline.rate_limiting.daily_quota import DailyQuota
from pipeline.rate_limiting.request_log import RequestLog
from pipeline.rate_limiting.throttle import RequestThrottle
from pipeline.settings.environment import Environment


def create_expense_analyst(
    environment: Environment,
    policy_text: str,
    request_log: RequestLog,
    daily_quota: DailyQuota,
    console: PipelineConsole,
) -> ExpenseAnalyst:
    executor = RequestExecutor(
        client=GeminiClient(environment.api_key, environment.model),
        model=environment.model,
        request_log=request_log,
        daily_quota=daily_quota,
        throttle=RequestThrottle(
            request_log, environment.model, environment.limits, on_wait=console.show_wait
        ),
        on_retry=console.show_retry,
    )
    return ExpenseAnalyst(executor, policy_text)
