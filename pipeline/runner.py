from pipeline.ai.analyst_factory import create_expense_analyst
from pipeline.inputs.claims_loader import load_claims
from pipeline.inputs.document_loader import load_documents
from pipeline.inputs.path_prompts import PipelinePaths
from pipeline.outputs.console import PipelineConsole
from pipeline.outputs.results_file import ResultsFile
from pipeline.policy.expense_policy import load_expense_policy
from pipeline.rate_limiting.daily_quota import DailyQuota
from pipeline.rate_limiting.request_log import RequestLog
from pipeline.settings.environment import Environment
from pipeline.settings.paths import REQUEST_LOG_PATH
from pipeline.stages.ai_stage import process_queue
from pipeline.stages.claim_queue import build_claim_queue
from pipeline.stages.resume import find_finished_ids
from pipeline.stages.static_stage import process_static_claims
from pipeline.static_checks.static_checker import run_static_checks


def run_pipeline(
    paths: PipelinePaths, environment: Environment, console: PipelineConsole
) -> None:
    claims = load_claims(paths.claims)
    library = load_documents(paths.documents, claims)
    policy = load_expense_policy()

    request_log = RequestLog(REQUEST_LOG_PATH)
    daily_quota = DailyQuota(request_log, environment.model, environment.limits)
    console.show_start(
        len(claims), environment.model, environment.limits, daily_quota.count_used()
    )
    daily_quota.ensure_available()

    results_file = ResultsFile(paths.results)
    finished_ids = find_finished_ids(results_file, claims)
    if finished_ids:
        console.show_resume(len(finished_ids))
    else:
        results_file.start_over()

    analyst = create_expense_analyst(
        environment, policy.text, request_log, daily_quota, console
    )

    static_reasons = run_static_checks(claims, library)
    static_claims = [
        claim for claim in claims if claim.id in static_reasons and claim.id not in finished_ids
    ]
    if static_claims:
        console.show_static_findings(static_claims, static_reasons)
        with console.show_classification():
            process_static_claims(static_claims, static_reasons, library, analyst, results_file)

    queue = build_claim_queue(claims, excluded_ids=finished_ids | static_reasons.keys())
    console.show_queue(len(queue), daily_quota.count_remaining())
    process_queue(queue, library, analyst, policy.limits, results_file, console)

    results = results_file.sort_by_claims(claims)
    console.show_summary(results, paths.results, daily_quota.count_used())
