from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from .group import PersonEstimate
from .selection import Eligibility, Selection, SelectionCriteria, check_eligibility

_INF = Decimal("Infinity")

@dataclass(frozen=True)
class TeamRow:
    estimate: PersonEstimate
    on_team: bool
    eligibility: Eligibility

def build_team_rows(selection: Selection, criteria: SelectionCriteria) -> list[TeamRow]:
    rows: list[TeamRow] = []
    for est in selection.team:
        rows.append(
            TeamRow(
                estimate=est,
                on_team=True,
                eligibility=check_eligibility(est, criteria),
            )
        )
    for est in selection.bench:
        rows.append(
            TeamRow(
                estimate=est,
                on_team=False,
                eligibility=check_eligibility(est, criteria),
            )
        )
    return rows

def _sort_name(row: TeamRow) -> tuple[str, str]:
    emp = row.estimate.employee
    return (emp.full_name.lower(), emp.employee_id)


def _sort_fit(row: TeamRow) -> tuple[int, str]:
    emp = row.estimate.employee
    return (emp.fit_score, emp.employee_id)


def _sort_cost(row: TeamRow) -> tuple[Decimal, str]:
    cost = row.estimate.two_year_total_gbp
    return (cost if cost is not None else _INF, row.estimate.employee.employee_id)


def _sort_start(row: TeamRow) -> tuple:
    return (row.eligibility.earliest_start, row.estimate.employee.employee_id)


def _sort_multiple(row: TeamRow) -> tuple[Decimal, str]:
    multiple = row.estimate.multiple_of_home_pay
    return (
        multiple if multiple is not None else _INF,
        row.estimate.employee.employee_id
    )

SORTS: dict[str, Callable[[TeamRow], object]] = {
    "name": _sort_name,
    "fit": _sort_fit,
    "cost": _sort_cost,
    "start": _sort_start,
    "multiple": _sort_multiple,
}


def _default_sort_key(row: TeamRow) -> tuple:
    emp = row.estimate.employee
    return (0 if row.on_team else 1, -emp.fit_score, emp.employee_id)


def sort_rows(
    rows: Sequence[TeamRow],
    sort_param: str | None = None,
) -> tuple[list[TeamRow], str]:
    raw = (sort_param or "").strip()
    descending = raw.startswith("-")
    key_name = raw[1:] if descending else raw

    if key_name not in SORTS:
        return sorted(rows, key=_default_sort_key), "default"

    key_fn = SORTS[key_name]
    ordered = sorted(rows, key=key_fn, reverse=descending)
    active_sort = f"-{key_name}" if descending else key_name
    return ordered, active_sort


def split_excluded(
    excluded: Iterable[tuple[PersonEstimate, str]],
) -> tuple[list[tuple[PersonEstimate, str]], list[tuple[str, int]]]:
    other_excluded: list[tuple[PersonEstimate, str]] = []
    filter_counts: Counter[str] = Counter()

    for est, reason in excluded:
        if reason.startswith("Not ") or reason.startswith("No "):
            filter_counts[reason] += 1
        else:
            other_excluded.append((est, reason))

    sorted_counts = sorted(
        filter_counts.items(),
        key=lambda item: (-item[1], item[0]),
    )
    return other_excluded, sorted_counts