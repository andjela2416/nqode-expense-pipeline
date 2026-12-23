from pipeline.domain.category import Category
from pipeline.domain.claim_analysis import TransportType
from pipeline.domain.money import format_eur
from pipeline.policy.claim_facts import ClaimFacts


def describe_approval(facts: ClaimFacts) -> str:
    match facts.category:
        case Category.MEAL:
            return describe_meal_approval(facts)
        case Category.TRANSPORT:
            return describe_transport_approval(facts)
        case Category.ACCOMMODATION:
            limit = format_eur(facts.limits.accommodation_per_night)
            return f"The room price is within the {limit} limit per night."
        case _:
            limit = format_eur(facts.limits.automatic_approval)
            return f"The amount is within the {limit} limit for automatic approval."


def describe_meal_approval(facts: ClaimFacts) -> str:
    if facts.analysis.client_name:
        limit = format_eur(facts.limits.client_meal)
        client = facts.analysis.client_name
        return f"The meal is within the {limit} limit for a meal with a client ({client})."
    return f"The meal is within the {format_eur(facts.limits.meal)} limit."


def describe_transport_approval(facts: ClaimFacts) -> str:
    match facts.analysis.transport_type:
        case TransportType.PUBLIC:
            return "Public transport is always approved."
        case TransportType.TAXI:
            return "The taxi ride was for business."
        case _:
            return "The trip was for business."
