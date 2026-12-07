from django.shortcuts import render
from django.http import HttpRequest, HttpResponse, JsonResponse
from decimal import Decimal, ROUND_HALF_UP
from django.views.decorators.http import require_POST
from django.urls import reverse

from .calculator import GrossUpConvergenceError, build_cost_table_result, PENNY
from .forms import AssignmentCostForm, cleaned_data_to_calculator_inputs
from .immigration import IMMIGRATION_ASSUMPTIONS, IMMIGRATION_COST_LINES, IMMIGRATION_COST_TOTAL_GBP, IMMIGRATION_ROUTES

def cost_estimate_view(request: HttpRequest) -> HttpResponse:
    result = None

    if request.method =="POST":
        form = AssignmentCostForm(request.POST)
        if form.is_valid():
            calculator_inputs = cleaned_data_to_calculator_inputs(form.cleaned_data)
            try:
                result = build_cost_table_result(**calculator_inputs)
            except GrossUpConvergenceError as e:
                form.add_error(None, str(e))

    else:
        form = AssignmentCostForm()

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
            "form": form,
            "result": result,
            "active_tab": "cost_estimate",
            "voice_result_totals": voice_result_totals,
            **base_voice_context(),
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
            **base_voice_context(),
        },
    )

def fmt_penny(value: Decimal) -> str:
    return str(value.quantize(PENNY, rounding=ROUND_HALF_UP))

def base_voice_context() -> dict:
    recommended = next(
        (route for route in IMMIGRATION_ROUTES if route.recommended),
        IMMIGRATION_ROUTES[0],
    )
    return {
        "voice_urls": {
            "cost_estimate": reverse("estimator:cost_estimate"),
            "immigration": reverse("estimator:immigration"),
            "cost_estimate_json": reverse("estimator:cost_estimate_json"),
        },
        "voice_immigration": {
            "total_gbp": fmt_penny(IMMIGRATION_COST_TOTAL_GBP),
            "recommended_route": recommended.name,
        },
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