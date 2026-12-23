from pipeline.domain.claim import Claim
from pipeline.outputs.results_file import ResultsFile


def find_finished_ids(results_file: ResultsFile, claims: list[Claim]) -> set[str]:
    saved_ids = {result.claim_id for result in results_file.read()}
    is_unfinished_run = saved_ids < {claim.id for claim in claims}
    return saved_ids if is_unfinished_run else set()
