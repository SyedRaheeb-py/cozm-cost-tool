from datetime import date
from collections import defaultdict

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, HttpResponse, JsonResponse
from decimal import Decimal, ROUND_HALF_UP
from django.views.decorators.http import require_POST
from django.urls import reverse

from . import immigration as immigration_module
from . import rules as rules_module
from .rules import Source, ESTV_CALCULATOR_SOURCE
from .calculator import GrossUpConvergenceError, build_cost_table_result, PENNY
from .forms import AssignmentCostForm, cleaned_data_to_calculator_inputs, MatchForm, GroupCriteriaForm
from .immigration import IMMIGRATION_ASSUMPTIONS, IMMIGRATION_COST_LINES, IMMIGRATION_COST_TOTAL_GBP, IMMIGRATION_ROUTES, immigration_breakdown
from .models import Employee
from .state import criteria_from_form, current_selection, save_selection
from .group import all_estimates, Assumptions, estimate_group
from .selection import rank_matches
from .presenters import build_team_rows, sort_rows, split_excluded
from .analytics import team_analytics, COMPONENT_DISPLAY_LABELS, COMPARISON_EXCLUDED_COMPONENTS
from .voice_intent import classify

def cost_estimate_view(request: HttpRequest) -> HttpResponse:
    if request.method == "POST" and not request.POST.get("action"):
        mode = "individual"
    else:
        mode = "individual" if request.GET.get("mode") == "individual" else "group"

    result = None
    form = AssignmentCostForm()
    own_figures_open = False
    employee_query = ""
    employee_error = None
    employee_search = []
    today = date.today()
    match_form = MatchForm(today=today)
    match_result = None

    group_form = GroupCriteriaForm(today=today)
    selection=None
    team_rows = []
    bench_rows = []
    excluded_other = []
    excluded_filter_counts = []
    over_by_gbp = None
    expired_team_message = None

    if mode == "individual":
        employee_search = [
            {
                "id": emp.employee_id,
                "name": emp.full_name,
                "role": emp.role,
                "department": emp.get_department_display(),
            }
            for emp in Employee.objects.order_by("last_name", "first_name")
        ]
        if "employee" in request.GET:
            employee_query = (request.GET.get("employee") or "").strip()
            if employee_query:
                emp = Employee.objects.filter(employee_id=employee_query).first()
                if emp is not None:
                    return redirect("estimator:person_detail", employee_id=emp.employee_id)
                employee_error = f"No employee with id {employee_query}"
        if request.GET.get("find"):
            match_form = MatchForm(request.GET, today=today)
            if match_form.is_valid():
                max_cost = match_form.cleaned_data["max_cost_gbp"]
                criteria = criteria_from_form(
                    match_form.cleaned_data,
                    today=today,
                    budget=max_cost,
                    headcount=5,
                )
                match_result = rank_matches(
                    all_estimates().estimates,
                    criteria,
                    max_cost,
                    limit=5,
                )
        if request.method =="POST":
            form = AssignmentCostForm(request.POST)
            own_figures_open = True
            if form.is_valid():
                calculator_inputs = cleaned_data_to_calculator_inputs(form.cleaned_data)
                try:
                    result = build_cost_table_result(**calculator_inputs)
                except GrossUpConvergenceError as e:
                    form.add_error(None, str(e))
    else:
        had_saved_team = "team" in request.session
        saved = current_selection(request.session, today=today) if had_saved_team else None
        if had_saved_team and saved is None:
            expired_team_message = "Your saved start date has passed. Choose a new one."

        if request.method == "POST":
            group_form = GroupCriteriaForm(request.POST, today=today)
            action = request.POST.get("action", "")
            if group_form.is_valid():
                criteria = criteria_from_form(
                    group_form.cleaned_data,
                    today=today,
                    budget=group_form.cleaned_data["budget_gbp"],
                    headcount=group_form.cleaned_data["headcount"],
                )
                if action == "update":
                    chosen_ids = request.POST.getlist("selected")
                    save_selection(request.session, criteria, "manual", chosen_ids)
                    return redirect(f"{reverse('estimator:cost_estimate')}?mode=group")
                if action == "suggest":
                    save_selection(request.session, criteria, "suggested", [])
                    return redirect(f"{reverse('estimator:cost_estimate')}?mode=group")
            elif saved is not None:
                selection = saved.selection
                criteria = saved.criteria
        elif saved is not None:
            selection = saved.selection
            criteria = saved.criteria
            group_form = GroupCriteriaForm(
                initial={
                    "headcount": criteria.headcount,
                    "budget_gbp": criteria.budget_gbp,
                    "start_date": criteria.start_date,
                    "department": criteria.department or "",
                    "seniority": criteria.seniority or "",
                    "skill": criteria.skill or "",
                },
                today=today,
            )

        
        if selection is not None and not selection.within_budget:
            over_by_gbp = abs(selection.difference_gbp)
        if selection is not None:
            raw_rows = build_team_rows(selection, criteria)
            sorted_rows, _ = sort_rows(raw_rows)
            team_rows = [row for row in sorted_rows if row.on_team]
            bench_rows = [row for row in sorted_rows if not row.on_team]
            excluded_other, excluded_filter_counts = split_excluded(selection.excluded or [])

    voice_result_totals = None
    if result is not None:
        voice_result_totals = {
            "year_1_total_gbp": fmt_penny(result.year_1_total_gbp),
            "year_2_total_gbp": fmt_penny(result.year_2_total_gbp),
            "two_year_total_gbp": fmt_penny(result.two_year_total_gbp),
            "multiple_of_home_pay": fmt_penny(result.multiple_of_home_pay),
        }
    
    return render(
        request,
        "estimator/cost_estimate.html",
        {
            "mode": mode,
            "form": form,
            "result": result,
            "employee_search": employee_search,
            "employee_query": employee_query,
            "employee_error": employee_error,
            "active_tab": "cost_estimate",
            "voice_result_totals": voice_result_totals,
            **base_voice_context(request),
            "match_form": match_form,
            "match_result": match_result,
            "own_figures_open": own_figures_open,
            "group_form": group_form,
            "selection": selection,
            "team_rows": team_rows,
            "bench_rows": bench_rows,
            "excluded_other": excluded_other,
            "excluded_filter_counts": excluded_filter_counts,
            "over_by_gbp": over_by_gbp,
            "expired_team_message": expired_team_message,
            "estv_calculator_url": ESTV_CALCULATOR_SOURCE.url,
        },
    )

def immigration_view(request: HttpRequest) -> HttpResponse:
    recommended_route = next(
        (route for route in IMMIGRATION_ROUTES if route.recommended),
        IMMIGRATION_ROUTES[0],
    )
    other_routes = tuple(
        route for route in IMMIGRATION_ROUTES if route is not recommended_route
    )

    return render(
        request,
        "estimator/immigration.html",
        {
            "active_tab": "immigration",
            "routes": IMMIGRATION_ROUTES,
            "recommended_route": recommended_route,
            "other_routes": other_routes,
            "cost_lines": IMMIGRATION_COST_LINES,
            "cost_total_gbp": IMMIGRATION_COST_TOTAL_GBP,
            "assumptions": IMMIGRATION_ASSUMPTIONS,
            **base_voice_context(request),
        },
    )

def fmt_penny(value: Decimal) -> str:
    return str(value.quantize(PENNY, rounding=ROUND_HALF_UP))

def base_voice_context(request: HttpRequest) -> dict:
    recommended = next(
        (route for route in IMMIGRATION_ROUTES if route.recommended),
        IMMIGRATION_ROUTES[0],
    )
    return {
        "voice_urls": {
            "cost_estimate": reverse("estimator:cost_estimate"),
            "analytics": reverse("estimator:analytics"),
            "immigration": reverse("estimator:immigration"),
            "sources": reverse("estimator:sources"),
            "cost_estimate_json": reverse("estimator:cost_estimate_json"),
            "voice_intent": reverse("estimator:voice_intent"),
        },
        "voice_immigration": {
            "total_gbp": fmt_penny(IMMIGRATION_COST_TOTAL_GBP),
            "recommended_route": recommended.name,
        },
        "voice_team": voice_team_summary(request),
    }

@require_POST
def cost_estimate_json_view(request: HttpRequest) -> JsonResponse:
    form = AssignmentCostForm(request.POST)
    if not form.is_valid():
        errors = {
            field: [str(e) for e in errs]
            for field, errs in form.errors.items()
        }
        return JsonResponse({"errors": errors}, status=400)
    
    calculator_inputs = cleaned_data_to_calculator_inputs(form.cleaned_data)
    try:
        result = build_cost_table_result(**calculator_inputs)
    except GrossUpConvergenceError as e:
        return JsonResponse({"errors": {"__all__": [str(e)]}}, status=400)

    return JsonResponse(
        {
            "year_1_total_gbp": fmt_penny(result.year_1_total_gbp),
            "year_2_total_gbp": fmt_penny(result.year_2_total_gbp),
            "two_year_total_gbp": fmt_penny(result.two_year_total_gbp),
            "multiple_of_home_pay": fmt_penny(result.multiple_of_home_pay),
        }
    )

def person_detail_view(request: HttpRequest, employee_id: str) -> HttpResponse:
    employee = get_object_or_404(Employee, employee_id=employee_id)
    group_result = estimate_group([employee], Assumptions())

    estimate = group_result.estimates[0] if group_result.estimates else None
    estimate_error = None
    if estimate is None:
        estimate_error = "Cost estimate could not be generated for this employee."
    elif getattr(estimate, "error", None):
        estimate_error = estimate.error

    immigration_lines = immigration_breakdown(employee)
    immigration_total_gbp = sum(
        (line.amount_gbp for line in immigration_lines),
        Decimal("0.00"),
    )
    voice_result_totals = None
    if estimate is not None and not getattr(estimate, "error", None) and estimate.cost_result is not None:
         voice_result_totals = {
            "person_name": f"{employee.first_name} {employee.last_name}".strip(),
            "year_1_total_gbp": fmt_penny(estimate.cost_result.year_1_total_gbp),
            "year_2_total_gbp": fmt_penny(estimate.cost_result.year_2_total_gbp),
            "two_year_total_gbp": fmt_penny(estimate.two_year_total_gbp),
            "multiple_of_home_pay": fmt_penny(estimate.multiple_of_home_pay),
        }

    return render(
        request,
        "estimator/person.html",
        {
            "active_tab": "cost_estimate",
            "employee": employee,
            "estimate": estimate,
            "estimate_error": estimate_error,
            "immigration_lines": immigration_lines,
            **base_voice_context(request),
            "immigration_total_gbp": immigration_total_gbp,
            "voice_result_totals": voice_result_totals,
        },
    )

def analytics_view(request: HttpRequest) -> HttpResponse:
    today = date.today()
    had_saved_team = "team" in request.session
    saved = current_selection(request.session, today=today) if had_saved_team else None

    if saved is None or saved.selection is None:
        return render(
            request,
            "estimator/analytics.html",
            {
                "active_tab": "analytics",
                "analytics": None,
                "chart_data": None,
                "expired_team_message": (
                    "Your saved start date has passed. Choose a new one."
                    if had_saved_team
                    else None
                ),
                **base_voice_context(request),
            },
        )

    analytics = team_analytics(saved.selection)
    budget_delta_gbp = analytics.budget_gbp - analytics.total_gbp
    within_budget = budget_delta_gbp >= Decimal("0")

    bar_order = [
        ("Home pay", "Home pay"),
        ("UK tax and employer charges", "UK tax and social security"),
        ("Assignment benefits", "Benefits"),
        ("Immigration", "Immigration"),
        ("Deductions", "Swiss deductions"),
    ]
    money_bars = [
        {
            "key": key,
            "label": label,
            "amount_gbp": float(analytics.component_totals_gbp.get(key, Decimal("0"))),
        }
        for key, label in bar_order
    ]

    dept_slices = [
        {
            "label": item.label,
            "amount_gbp": float(item.total_gbp),
            "share_pct": float(item.share_pct),
            "headcount": item.headcount,
        }
        for item in analytics.breakdown
    ]

    departments = {
        est.employee.get_department_display()
        for est in saved.selection.team
        if not est.error
    }
    single_department = (
        next(iter(departments))
        if analytics.breakdown_by == "role" and len(departments) == 1
        else None
    )
    
    chart_data = {
        "money_bars": money_bars,
        "departments": dept_slices,
        "breakdown_by": analytics.breakdown_by,
    }

    total_net = sum(item["amount_gbp"] for item in money_bars)
    home_pay_amount = next(
        (item["amount_gbp"] for item in money_bars if item["key"] == "Home pay"),
        0.0,
    )
    home_pay_pct = round((home_pay_amount / total_net) * 100) if total_net > 0 else None
    budget_used_pct = (
        round(float((analytics.total_gbp / analytics.budget_gbp) * Decimal("100")), 1)
        if analytics.budget_gbp > 0
        else None
    )
    top_group = dept_slices[0] if dept_slices else None

    voice_analytics = {
        "budget_used_pct": budget_used_pct,
        "home_pay_pct": home_pay_pct,
        "top_group_label": top_group["label"] if top_group else None,
        "top_group_share_pct": top_group["share_pct"] if top_group else None,
        "breakdown_by": analytics.breakdown_by,
    }

    return render(
        request,
        "estimator/analytics.html",
        {
            "active_tab": "analytics",
            "analytics": analytics,
            "budget_delta_gbp": abs(budget_delta_gbp),
            "within_budget": within_budget,
            "chart_data": chart_data,
            "breakdown_by": analytics.breakdown_by,
            "breakdown_department": single_department,
            "criteria": saved.criteria,
            "voice_analytics": voice_analytics,
            "expired_team_message": None,
            **base_voice_context(request),
        },
    )

def sources_view(request: HttpRequest) -> HttpResponse:
    seen_ids: set[int] = set()
    grouped: dict[str, list[Source]] = defaultdict(list)

    for mod in (rules_module, immigration_module):
        for attr in dir(mod):
            val = getattr(mod, attr)
            if isinstance(val, Source) and id(val) not in seen_ids:
                seen_ids.add(id(val))
                grouped[val.category or "Other"].append(val)

    order = ["UK tax", "Social security", "Benefits", "Immigration", "Swiss"]
    grouped_sources = [(cat, grouped.pop(cat)) for cat in order if cat in grouped]
    grouped_sources.extend((cat, grouped[cat]) for cat in sorted(grouped))

    return render(
        request,
        "estimator/sources.html",
        {
            "active_tab": "sources",
            "grouped_sources": grouped_sources,
            **base_voice_context(request),
        },
    )

def voice_team_summary(request: HttpRequest) -> dict | None:
    saved = current_selection(request.session, today=date.today())
    if saved is None or saved.selection is None:
        return None

    selection = saved.selection
    analytics = team_analytics(selection)

    difference_gbp = abs(analytics.budget_gbp - analytics.total_gbp)
    within_budget = analytics.total_gbp <= analytics.budget_gbp

    most_expensive_name = None
    most_expensive_gbp = None
    if analytics.top_expensive:
        top_item = analytics.top_expensive[0]
        top_est = getattr(top_item, "estimate", top_item)
        emp = getattr(top_est, "employee", None)
        if emp is not None:
            most_expensive_name = f"{emp.first_name} {emp.last_name}".strip()
        most_expensive_gbp = fmt_penny(getattr(top_est, "two_year_total_gbp", Decimal("0")))

    eligible_components = [
        (key, amount)
        for key, amount in analytics.component_totals_gbp.items()
        if key not in COMPARISON_EXCLUDED_COMPONENTS
    ]
    if eligible_components:
        biggest_key, biggest_amount = max(eligible_components, key=lambda pair: pair[1])
        biggest_cost_label = COMPONENT_DISPLAY_LABELS.get(biggest_key, biggest_key)
        biggest_cost_gbp = fmt_penny(biggest_amount)
    else:
        biggest_cost_label = None
        biggest_cost_gbp = None

    saved_criteria = getattr(saved, "criteria", None)
    headcount = (
        saved_criteria.headcount
        if saved_criteria is not None and getattr(saved_criteria, "headcount", None) is not None
        else analytics.team_size
    )

    return {
        "team_size": analytics.team_size,
        "headcount": headcount,
        "total_gbp": fmt_penny(analytics.total_gbp),
        "budget_gbp": fmt_penny(analytics.budget_gbp),
        "difference_gbp": fmt_penny(difference_gbp),
        "within_budget": within_budget,
        "tax_on_tax_gbp": fmt_penny(analytics.total_tax_on_tax_gbp),
        "most_expensive_name": most_expensive_name,
        "most_expensive_gbp": most_expensive_gbp,
        "biggest_cost_label": biggest_cost_label,
        "biggest_cost_gbp": biggest_cost_gbp,
    }

@require_POST
def voice_intent_view(request:HttpRequest) -> JsonResponse:
    text = (request.POST.get("text") or "").strip()
    if not text:
        return JsonResponse({"error": "Missing text."}, status=400)
    text = text[:300]
    intent, tab, method = classify(text)
    return JsonResponse({"intent": intent, "tab": tab, "method": method})