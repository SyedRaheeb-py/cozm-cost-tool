NAV_ITEMS = (
    ("cost_estimate", "estimator:cost_estimate", "Cost estimate"),
    ("analytics", "estimator:analytics", "Analytics"),
    ("immigration", "estimator:immigration", "Immigration"),
    ("sources", "estimator:sources", "Sources"),
)

def estimator_nav(request):
    return {"nav_items": NAV_ITEMS}