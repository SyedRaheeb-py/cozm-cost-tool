from django.shortcuts import render
from django.http import HttpRequest, HttpResponse

from .calculator import GrossUpConvergenceError, build_cost_table_result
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

    return render(
        request,
        "estimator/cost_estimate.html",
        {
            "form": form,
            "result": result,
            "active_tab": "cost_estimate",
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
        },
    )

    