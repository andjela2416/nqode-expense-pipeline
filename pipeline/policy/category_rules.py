from pipeline.domain.category import Category
from pipeline.domain.claim_analysis import LineItem
from pipeline.domain.money import format_eur
from pipeline.policy.claim_facts import ClaimFacts
from pipeline.policy.rule_outcome import PolicyRule, RuleOutcome, reject, send_to_review

MEAL_CATEGORIES = frozenset({Category.MEAL})
AUTOMATIC_APPROVAL_CATEGORIES = frozenset(
    {Category.EQUIPMENT, Category.SOFTWARE, Category.SERVICES, Category.OTHER}
)


def check_meal_limit(facts: ClaimFacts) -> RuleOutcome | None:
    amount = facts.sum_categories(MEAL_CATEGORIES)
    has_client = bool(facts.analysis.client_name)
    limit = facts.limits.client_meal if has_client else facts.limits.meal
    if amount <= limit:
        return None
    meal_kind = "with a client" if has_client else "without a named client"
    return reject(
        f"The meal costs {format_eur(amount)}, "
        f"over the {format_eur(limit)} limit for a meal {meal_kind}."
    )


def check_accommodation_limit(facts: ClaimFacts) -> RuleOutcome | None:
    rooms = [
        item for item in facts.analysis.line_items if item.category == Category.ACCOMMODATION
    ]
    outcomes = (check_room_price(room, facts) for room in rooms)
    return next((outcome for outcome in outcomes if outcome), None)


def check_room_price(room: LineItem, facts: ClaimFacts) -> RuleOutcome | None:
    limit = facts.limits.accommodation_per_night
    if room.amount <= limit * (room.nights or 1):
        return None
    if not room.nights:
        return send_to_review(
            f"The document does not show how many nights {format_eur(room.amount)} covers, "
            f"so check that the price is at most {format_eur(limit)} per night."
        )
    return reject(
        f"The room costs {format_eur(room.amount / room.nights)} per night, "
        f"over the {format_eur(limit)} limit."
    )


def check_automatic_approval_limit(facts: ClaimFacts) -> RuleOutcome | None:
    amount = facts.sum_categories(AUTOMATIC_APPROVAL_CATEGORIES)
    limit = facts.limits.automatic_approval
    if amount <= limit:
        return None
    return send_to_review(
        f"{format_eur(amount)} is over the {format_eur(limit)} limit for automatic approval, "
        "so check that the purchase was needed and agreed in advance."
    )


CATEGORY_RULES: tuple[PolicyRule, ...] = (
    check_meal_limit,
    check_accommodation_limit,
    check_automatic_approval_limit,
)
