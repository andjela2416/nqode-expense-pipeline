from collections import defaultdict
from decimal import Decimal

from pipeline.domain.category import Category
from pipeline.domain.claim_analysis import LineItem


def determine_category(line_items: list[LineItem]) -> Category:
    totals = sum_by_category(line_items)
    return max(totals, key=lambda category: abs(totals[category]))


def sum_by_category(line_items: list[LineItem]) -> dict[Category, Decimal]:
    totals = defaultdict(Decimal)
    for item in line_items:
        totals[item.category] += item.amount
    return totals
