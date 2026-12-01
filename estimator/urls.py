from django.urls import path
from . import views

app_name = "estimator"

urlpatterns = [
    path("", views.cost_estimate_view, name="cost_estimate"),
    path("immigration/", views.immigration_view, name="immigration"),
]