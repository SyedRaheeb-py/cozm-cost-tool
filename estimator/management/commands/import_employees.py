import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.db import transaction

from estimator.models import Employee

class Command(BaseCommand):
    help = "Import employee records from a CSV file into the database"

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            type=str,
            default="estimator/data/employees.csv",
            help="Path to the input CSV (default: estimator/data/employees.csv)",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["path"])

        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        employees = []

        with csv_path.open("r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            for line_num, row in enumerate(reader, start=2):
                try:
                    raw_override = (row.get("swiss_tax_override_chf") or "").strip()
                    swiss_tax_override_chf = (
                        Decimal(raw_override) if raw_override else None
                    )
                    employee = Employee(
                        employee_id = row["employee_id"].strip(),
                        first_name = row["first_name"].strip(),
                        last_name = row["last_name"].strip(),
                        department = row["department"].strip(),
                        seniority = row["seniority"].strip(),
                        family = row["family"].strip(),
                        role = row["role"].strip(),
                        salary_chf = Decimal(row["salary_chf"]),
                        bonus_chf = Decimal(row["bonus_chf"]),
                        children = int(row["children"]),
                        skills = row["skills"].strip(),
                        fit_score = int(row["fit_score"]),
                        available_from = date.fromisoformat(row["available_from"]),
                        notice_weeks = int(row["notice_weeks"]),
                        swiss_tax_override_chf = swiss_tax_override_chf,
                    )
                    employee.full_clean(validate_unique=False)
                except (KeyError, ValueError, TypeError, ValidationError) as e:
                    raise CommandError(f"Invalid row {line_num} in {csv_path}: {e}") from e

                employees.append(employee)

        with transaction.atomic():
            Employee.objects.all().delete()
            Employee.objects.bulk_create(employees)

        self.stdout.write(
            self.style.SUCCESS(f"Imported {len(employees)} employees from {csv_path}")
        )