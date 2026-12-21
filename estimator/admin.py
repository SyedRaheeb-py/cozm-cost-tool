from django.contrib import admin
from .models import Employee

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_id",
        "full_name",
        "department",
        "seniority",
        "salary_chf",
        "fit_score",
    )
    list_filter = ("department", "family", "seniority")
    search_fields = ("first_name", "last_name", "skills")