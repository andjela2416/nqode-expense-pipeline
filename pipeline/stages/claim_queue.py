from collections import deque
from collections.abc import Container

from pipeline.domain.claim import Claim


def build_claim_queue(claims: list[Claim], excluded_ids: Container[str]) -> deque[Claim]:
    return deque(claim for claim in claims if claim.id not in excluded_ids)
