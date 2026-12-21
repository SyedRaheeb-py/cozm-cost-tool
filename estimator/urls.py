from django.urls import path
from . import views

app_name = "estimator"

urlpatterns = [
    path("", views.cost_estimate_view, name="cost_estimate"),
    path("immigration/", views.immigration_view, name="immigration"),
    path("estimate/json/", views.cost_estimate_json_view, name="cost_estimate_json"),
    path("people/<str:employee_id>/", views.person_detail_view, name="person_detail"),
    path("analytics/", views.analytics_view, name="analytics"),
    path("sources/", views.sources_view, name="sources"),
    path("voice/intent/", views.voice_intent_view, name="voice_intent"),
]