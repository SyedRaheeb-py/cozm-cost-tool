from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from .rules import PENNY
from .models import Family

ZERO = Decimal("0")
HUNDRED = Decimal("100")
ONE_DP = Decimal("0.1")

COMPONENT_DISPLAY_LABELS: dict[str, str] = {
    "Home pay": "Home pay",
    "Assignment benefits": "Assignment benefits",
    "UK tax and employer charges": "UK tax and social security",
    "Deductions": "Deductions",
    "Immigration": "Immigration",
}

COMPARISON_EXCLUDED_COMPONENTS = {"Home pay", "Deductions"}

@dataclass(frozen=True)
class DepartmentBreakdown:
    department: str
    total_gbp: Decimal
    headcount: int
    share_pct: Decimal


@dataclass(frozen=True)
class ExpensivePersonReason:
    estimate: object
    reason: str
    gap_gbp: Decimal


@dataclass(frozen=True)
class TeamAnalytics:
    team_size: int
    total_gbp: Decimal
    budget_gbp: Decimal
    budget_used_pct: Decimal
    average_cost_gbp: Decimal
    cheapest_cost_gbp: Decimal
    most_expensive_cost_gbp: Decimal
    component_totals_gbp: dict[str, Decimal]
    total_gross_up_tax_gbp: Decimal
    total_tax_on_tax_gbp: Decimal
    tax_on_tax_share_pct: Decimal
    by_department: tuple[DepartmentBreakdown, ...]
    top_expensive: tuple[ExpensivePersonReason, ...]
    assumptions: tuple[str, ...]

def _pct(part: Decimal, whole: Decimal, quant: Decimal = ONE_DP) -> Decimal:
    if whole <= ZERO:
        return ZERO
    return ((part / whole) * HUNDRED).quantize(quant, rounding=ROUND_HALF_UP)

def _family_suffix(employee) -> str:
    family = employee.family
    children = employee.children or 0

    if family == Family.PARTNER_CHILDREN:
        label = "partner and 1 child" if children == 1 else f"partner and {children} children"
        return f" ({label})"
    if family == Family.PARTNER:
        return " (partner)"
    return ""

def _person_components(estimate) -> dict[str, Decimal]:
    components = dict(estimate.cost_result.component_totals())
    components["Immigration"] = components.get("Immigration", ZERO) + estimate.immigration_cost_gbp
    return components

def team_analytics(selection) -> TeamAnalytics:
    valid_estimates = [est for est in selection.team if not est.error]
    team_size = len(valid_estimates)
    budget_gbp = selection.budget_gbp

    if team_size == 0:
        return TeamAnalytics(
            team_size=0,
            total_gbp=ZERO,
            budget_gbp=budget_gbp,
            budget_used_pct=ZERO,
            average_cost_gbp=ZERO,
            cheapest_cost_gbp=ZERO,
            most_expensive_cost_gbp=ZERO,
            component_totals_gbp={},
            total_gross_up_tax_gbp=ZERO,
            total_tax_on_tax_gbp=ZERO,
            tax_on_tax_share_pct=ZERO,
            by_department=(),
            top_expensive=(),
            assumptions=(),
        )

    costs = [est.two_year_total_gbp for est in valid_estimates]
    total_gbp = sum(costs, ZERO)
    average_cost_gbp = (total_gbp / Decimal(team_size)).quantize(PENNY, rounding=ROUND_HALF_UP)
    cheapest_cost_gbp = min(costs)
    most_expensive_cost_gbp = max(costs)
    budget_used_pct = _pct(total_gbp, budget_gbp, ONE_DP)

    component_totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    per_person_components = []
    total_gross_up_tax_gbp = ZERO
    total_tax_on_tax_gbp = ZERO

    for est in valid_estimates:
        person_comp = _person_components(est)
        per_person_components.append((est, person_comp))
        for comp_name, amount in person_comp.items():
            component_totals[comp_name] += amount
        total_gross_up_tax_gbp += est.cost_result.gross_up_tax_gbp
        total_tax_on_tax_gbp += est.cost_result.tax_on_tax_gbp

    tax_on_tax_share_pct = _pct(total_tax_on_tax_gbp, total_gbp, ONE_DP)

    dept_totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    dept_counts: dict[str, int] = defaultdict(int)
    for est in valid_estimates:
        dept_label = est.employee.get_department_display()
        dept_totals[dept_label] += est.two_year_total_gbp
        dept_counts[dept_label] += 1

    by_department = tuple(
        DepartmentBreakdown(
            department=dept,
            total_gbp=dept_total,
            headcount=dept_counts[dept],
            share_pct=_pct(dept_total, total_gbp, ONE_DP),
        )
        for dept, dept_total in sorted(
            dept_totals.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    )

    comparable_keys = [
        key for key in component_totals
        if key not in COMPARISON_EXCLUDED_COMPONENTS
    ]
    component_averages = {
        key: component_totals[key] / Decimal(team_size)
        for key in comparable_keys
    }

    ranked_estimates = sorted(
        per_person_components,
        key=lambda pair: pair[0].two_year_total_gbp,
        reverse=True,
    )[:5]

    top_expensive_list = []
    for est, person_comp in ranked_estimates:
        best_comp = ""
        best_gap = Decimal("-Infinity")
        for key in comparable_keys:
            gap = person_comp.get(key, ZERO) - component_averages[key]
            if gap > best_gap:
                best_gap = gap
                best_comp = key

        if not best_comp or best_gap <= ZERO:
            best_gap = ZERO
            reason = "Closest to team average across non-pay components"
        else:
            label = COMPONENT_DISPLAY_LABELS.get(best_comp, best_comp)
            gap_fmt = f"£{best_gap.quantize(PENNY, rounding=ROUND_HALF_UP):,.2f}"
            suffix = (
                _family_suffix(est.employee)
                if best_comp in ("Immigration", "Assignment benefits")
                else ""
            )
            reason = f"{label} {gap_fmt} above team average{suffix}"

        top_expensive_list.append(
            ExpensivePersonReason(
                estimate=est,
                reason=reason,
                gap_gbp=best_gap.quantize(PENNY, rounding=ROUND_HALF_UP),
            )
        )

    assumptions = valid_estimates[0].cost_result.assumptions

    return TeamAnalytics(
        team_size=team_size,
        total_gbp=total_gbp,
        budget_gbp=budget_gbp,
        budget_used_pct=budget_used_pct,
        average_cost_gbp=average_cost_gbp,
        cheapest_cost_gbp=cheapest_cost_gbp,
        most_expensive_cost_gbp=most_expensive_cost_gbp,
        component_totals_gbp=dict(component_totals),
        total_gross_up_tax_gbp=total_gross_up_tax_gbp,
        total_tax_on_tax_gbp=total_tax_on_tax_gbp,
        tax_on_tax_share_pct=tax_on_tax_share_pct,
        by_department=by_department,
        top_expensive=tuple(top_expensive_list),
        assumptions=assumptions,
    )