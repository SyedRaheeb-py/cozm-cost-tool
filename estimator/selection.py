from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from .calculator import PENNY
from .group import PersonEstimate
from .immigration import VISA_LEAD_TIME_DAYS

_INF = Decimal("Infinity")

@dataclass(frozen=True)
class SelectionCriteria:
    budget_gbp: Decimal
    start_date: date
    today: date
    headcount: int = 20
    department: str | None = None
    seniority: str | None = None
    skill: str | None = None

    def __post_init__(self) -> None:
        if self.budget_gbp <= Decimal("0"):
            raise ValueError("Budget must be greater than 0.")
        if self.headcount < 1:
            raise ValueError("Headcount must be at least 1.")
        if self.start_date < self.today:
            raise ValueError("Start date cannot be before today.")

@dataclass(frozen=True)
class Eligibility:
    eligible: bool
    earliest_start: date
    reason: str = ""

@dataclass(frozen=True)
class MatchResult:
    matches: tuple[tuple[PersonEstimate, Eligibility], ...]
    eligible_count: int
    over_cost_count: int
    excluded_count: int
    messages: tuple[str, ...]

def earliest_start(employee, today: date):
    notice_ready = today + timedelta(weeks=employee.notice_weeks)
    visa_ready = today + timedelta(days=VISA_LEAD_TIME_DAYS)
    return max(employee.available_from, notice_ready, visa_ready)

def _format_date(value: date) -> str:
    return f"{value.day} {value.strftime('%b %Y')}"

def check_eligibility(estimate: PersonEstimate, criteria: SelectionCriteria) -> Eligibility:
    emp = estimate.employee
    start = earliest_start(emp, criteria.today)

    if estimate.error or estimate.two_year_total_gbp is None:
        return Eligibility(False, start, "Couldn't calculate cost")

    if criteria.department is not None and emp.department != criteria.department:
        return Eligibility(False, start, f"Not in {emp.get_department_display()}")

    if criteria.seniority is not None and emp.seniority != criteria.seniority:
        return Eligibility(False, start, f"Not {emp.get_seniority_display()}")

    if criteria.skill is not None:
        wanted_skills = [
            part.strip()
            for part in criteria.skill.split(",")
            if part.strip()
        ]
        normalized = {item.strip().lower() for item in emp.skills_list}
        for skill in wanted_skills:
            if skill.lower() not in normalized:
                return Eligibility(False, start, f"No {skill} skill")

    if start > criteria.start_date:
        return Eligibility(False, start, f"Earliest start {_format_date(start)}")

    return Eligibility(True, start, "")

def cost_per_fit(estimate: PersonEstimate) -> Decimal:
    fit = estimate.employee.fit_score
    if estimate.two_year_total_gbp is None or fit <= 0:
        return _INF
    return estimate.two_year_total_gbp / Decimal(estimate.employee.fit_score)

@dataclass(frozen=True)
class Selection:
    team: tuple[PersonEstimate, ...]
    bench: tuple[PersonEstimate, ...]
    excluded: tuple[tuple[PersonEstimate, str], ...]
    budget_gbp: Decimal
    total_gbp: Decimal
    difference_gbp: Decimal
    within_budget: bool
    average_cost_gbp: Decimal
    average_fit: Decimal
    swaps: int
    messages: tuple[str, ...]

def _round_money(amount: Decimal) -> Decimal:
    return amount.quantize(PENNY, rounding=ROUND_HALF_UP)

def _build_selection(
        team: Iterable[PersonEstimate],
        bench: Iterable[PersonEstimate],
        excluded: Iterable[tuple[PersonEstimate, str]],
        criteria: SelectionCriteria,
        swaps: int,
        messages: Iterable[str],
) -> Selection:
    team_tuple = tuple(team)
    bench_tuple = tuple(bench)
    excluded_tuple = tuple(excluded)
    messages_tuple = tuple(messages)

    raw_total = sum(
        (p.two_year_total_gbp for p in team_tuple if p.two_year_total_gbp is not None),
        Decimal("0.00"),
    )
    total_gbp = _round_money(raw_total)
    budget_gbp = _round_money(criteria.budget_gbp)
    difference_gbp = _round_money(budget_gbp - total_gbp)
    within_budget = total_gbp <= budget_gbp

    if team_tuple:
        count = Decimal(len(team_tuple))
        average_cost_gbp = _round_money(raw_total / count)
        total_fit = sum(
            (Decimal(p.employee.fit_score) for p in team_tuple),
            Decimal("0"),
        )
        average_fit = (total_fit / count).quantize(PENNY, rounding=ROUND_HALF_UP)
    else:
        average_cost_gbp = Decimal("0.00")
        average_fit = Decimal("0.00")

    return Selection(
        team=team_tuple,
        bench=bench_tuple,
        excluded=excluded_tuple,
        budget_gbp=budget_gbp,
        total_gbp=total_gbp,
        difference_gbp=difference_gbp,
        within_budget=within_budget,
        average_cost_gbp=average_cost_gbp,
        average_fit=average_fit,
        swaps=swaps,
        messages=messages_tuple,
    )

def _estimate_sort_key(estimate:PersonEstimate) -> tuple:
    emp = estimate.employee
    cost = estimate.two_year_total_gbp if estimate.two_year_total_gbp is not None else _INF
    return (-emp.fit_score, cost, emp.employee_id)

def suggest_team(
        estimates: Iterable[PersonEstimate],
        criteria: SelectionCriteria,
) -> Selection:
    eligible: list[PersonEstimate] = []
    excluded: list[tuple[PersonEstimate, str]] = []

    for est in estimates:
        result = check_eligibility(est, criteria)
        if result.eligible:
            eligible.append(est)
        else:
            excluded.append((est, result.reason))

    eligible.sort(key=_estimate_sort_key)

    messages: list[str] = []
    total_count = len(eligible) + len(excluded)
    if len(eligible) < criteria.headcount:
        messages.append(
            f"Only {len(eligible)} of {total_count} people can start by "
            f"{_format_date(criteria.start_date)}"
        )

    team = eligible[: criteria.headcount]
    bench = eligible[criteria.headcount :]

    def team_total() -> Decimal:
        return sum(
            (p.two_year_total_gbp for p in team if p.two_year_total_gbp is not None),
            Decimal("0.00"),
        )

    swaps = 0
    max_swaps = max(1, criteria.headcount * max(1, len(eligible)))
    hit_swap_limit = False

    while team_total() > criteria.budget_gbp and bench:
        if swaps >= max_swaps:
            hit_swap_limit = True
            break

        team_ranked_worst = sorted(
            enumerate(team),
            key=lambda pair: (-cost_per_fit(pair[1]), pair[1].employee.employee_id),
        )

        swapped = False
        for team_idx, member in team_ranked_worst:
            member_cost = member.two_year_total_gbp
            if member_cost is None:
                continue

            cheaper_bench = [
                (b_idx, candidate)
                for b_idx, candidate in enumerate(bench)
                if candidate.two_year_total_gbp is not None
                and candidate.two_year_total_gbp < member_cost
            ]
            if not cheaper_bench:
                continue

            best_b_idx, replacement = min(
                cheaper_bench,
                key=lambda pair: (
                    -pair[1].employee.fit_score,
                    pair[1].two_year_total_gbp,
                    pair[1].employee.employee_id,
                ),
            )
            team[team_idx] = replacement
            bench[best_b_idx] = member
            swaps += 1
            swapped = True
            break

        if not swapped:
            break

    final_total = _round_money(team_total())
    if final_total > criteria.budget_gbp:
        over_by = _round_money(final_total - criteria.budget_gbp)
        messages.append(
            f"Can't get under budget: over by £{over_by:,.2f}. "
            "Raise the budget or lower the headcount."
        )
    if hit_swap_limit:
        messages.append("Stopped after reaching the maximum swap safety limit.")

    return _build_selection(team, bench, excluded, criteria, swaps, messages)

def evaluate_team(
    chosen_ids: Iterable[str],
    estimates: Iterable[PersonEstimate],
    criteria: SelectionCriteria,
)  -> Selection:
    estimate_list = list(estimates)
    by_id = {est.employee.employee_id: est for est in estimate_list}

    eligibility_map: dict[str, Eligibility] = {}
    excluded: list[tuple[PersonEstimate, str]] = []
    for est in estimate_list:
        elig = check_eligibility(est, criteria)
        eligibility_map[est.employee.employee_id] = elig
        if not elig.eligible:
            excluded.append((est, elig.reason))

    messages: list[str] = []
    team: list[PersonEstimate] = []
    seen_ids: set[str] = set()

    for raw_id in chosen_ids:
        if raw_id not in by_id:
            messages.append(f"Unknown employee ID ignored: {raw_id}")
            continue
        if raw_id in seen_ids:
            continue
        seen_ids.add(raw_id)

        est = by_id[raw_id]
        team.append(est)

        elig = eligibility_map[raw_id]
        if not elig.eligible:
            emp = est.employee
            messages.append(f"{emp.full_name}: {elig.reason}")

    bench = [est for est in estimate_list if eligibility_map[est.employee.employee_id].eligible and est.employee.employee_id not in seen_ids]

    if len(team) != criteria.headcount:
        messages.append(f"{len(team)} chosen, {criteria.headcount} needed")

    return _build_selection(team, bench, excluded, criteria, swaps=0, messages=messages)

def _format_gbp(amount: Decimal) -> str:
    rounded = _round_money(amount)
    if rounded == rounded.to_integral_value():
        return f"£{int(rounded):,}"
    return f"£{rounded:,.2f}"

def rank_matches(
    estimates: Iterable[PersonEstimate],
    criteria: SelectionCriteria,
    max_cost_gbp: Decimal,
    limit: int = 5,
) -> MatchResult:
    cost_cap = _round_money(Decimal(max_cost_gbp))
    eligible_pairs: list[tuple[PersonEstimate, Eligibility]] = []
    excluded_count = 0

    for est in estimates:
        elig = check_eligibility(est, criteria)
        if not elig.eligible:
            excluded_count += 1
            continue
        eligible_pairs.append((est, elig))

    eligible_count = len(eligible_pairs)

    within_cap: list[tuple[PersonEstimate, Eligibility]] = []
    over_cost_count = 0
    for est, elig in eligible_pairs:
        total = est.two_year_total_gbp
        if total is None or total > cost_cap:
            over_cost_count += 1
            continue
        within_cap.append((est, elig))

    within_cap.sort(key=lambda pair: _estimate_sort_key(pair[0]))
    selected = tuple(within_cap[: max(0, limit)])

    messages: list[str] = []
    if not selected:
        messages.append("No one matches these requirements")
    elif len(selected) < limit:
        noun = "person" if len(selected) == 1 else "people"
        messages.append(f"Only {len(selected)} {noun} match")

    if over_cost_count > 0:
        messages.append(
            f"{over_cost_count} more match but cost over {_format_gbp(cost_cap)}"
        )

    return MatchResult(
        matches=selected,
        eligible_count=eligible_count,
        over_cost_count=over_cost_count,
        excluded_count=excluded_count,
        messages=tuple(messages),
    )