from collections.abc import Iterable, MutableMapping
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, NamedTuple

from .selection import SelectionCriteria, Selection, evaluate_team, suggest_team
from .group import all_estimates
from .models import Employee

SESSION_TEAM_KEY = "team"

class SavedSelection(NamedTuple):
    selection: Selection
    criteria: SelectionCriteria

def _blank_to_none(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned if cleaned else None
    return value


def criteria_from_form(
    cleaned_data: dict[str, Any],
    today: date,
    budget: Decimal,
    headcount: int,
) -> SelectionCriteria:
    """Build a SelectionCriteria from validated GroupCriteriaForm or MatchForm data.
    Converts empty/whitespace-only filter strings to None.
    """
    return SelectionCriteria(
        budget_gbp=Decimal(budget),
        start_date=cleaned_data["start_date"],
        today=today,
        headcount=headcount,
        department=_blank_to_none(cleaned_data.get("department")),
        seniority=_blank_to_none(cleaned_data.get("seniority")),
        skill=_blank_to_none(cleaned_data.get("skill")),
    )

def save_selection(
        session: MutableMapping[str, Any],
        criteria: SelectionCriteria,
        mode: str,
        chosen_ids: Iterable[str] = (),
) -> None:
    session[SESSION_TEAM_KEY] = {
        "mode": mode,
        "budget_gbp": str(criteria.budget_gbp),
        "start_date": criteria.start_date.isoformat(),
        "headcount": criteria.headcount,
        "department": _blank_to_none(criteria.department),
        "seniority": _blank_to_none(criteria.seniority),
        "skill": _blank_to_none(criteria.skill),
        "chosen_ids": list(chosen_ids),
    }

def current_selection(
        session: MutableMapping[str, Any],
        today: date | None = None,
) -> SavedSelection | None:
    payload = session.get(SESSION_TEAM_KEY)
    if not isinstance(payload, dict):
        return None

    resolved_today = today or date.today()
    try:
        start_date = date.fromisoformat(payload["start_date"])
        if start_date < resolved_today:
            session.pop(SESSION_TEAM_KEY, None)
            return None

        criteria = SelectionCriteria(
            budget_gbp=Decimal(payload["budget_gbp"]),
            start_date=start_date,
            today=resolved_today,
            headcount=int(payload["headcount"]),
            department=_blank_to_none(payload.get("department")),
            seniority=_blank_to_none(payload.get("seniority")),
            skill=_blank_to_none(payload.get("skill")),
        )
        group = all_estimates()
        mode = payload.get("mode", "suggested")
        if mode == "manual":
            chosen_ids = list(payload.get("chosen_ids") or ())
            selection = evaluate_team(chosen_ids, group.estimates, criteria)
        else:
            selection = suggest_team(group.estimates, criteria)
    except (KeyError, ValueError, TypeError, InvalidOperation):
        session.pop(SESSION_TEAM_KEY, None)
        return None

    return SavedSelection(selection=selection, criteria=criteria)

def employee_choices() -> list[tuple[str, str]]:
    employees = Employee.objects.only(
        "employee_id",
        "first_name",
        "last_name",
        "role",
    ).order_by("employee_id")

    return [
        (
            emp.employee_id,
            f"{emp.first_name} {emp.last_name} | {emp.role}",
        )
        for emp in employees
    ]