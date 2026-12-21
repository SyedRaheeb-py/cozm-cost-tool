from datetime import date, timedelta
import random
from pathlib import Path
import csv
from django.core.management.base import BaseCommand
from estimator.models import Department, Seniority, Family

class Command(BaseCommand):
    help = "Generate synthetic employee records and write them to a CSV"

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=200,
            help="Number of employee records to generate (default:200)",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=42,
            help="Random seed for reproducibility (default:42)",
        )
        parser.add_argument(
            "--out",
            type=str,
            default="estimator/data/employees.csv",
            help="Output CSV path (default:estimator/data/employees.csv)",
        )

    def handle(self, *args, **options):
        count = options["count"]
        seed = options["seed"]
        out_path = options["out"]

        rng = random.Random(seed)

        first_names = [
            "Hans", "Peter", "Markus", "Monika", "Urs", 
            "Reto", "Beat", "Heidi", "Jean", "Pierre", 
            "Nicolas", "Isabelle", "Nathalie","Catherine","Marco",
            "Luca","Alessandro","Elena", "Giulia","Francesca", 
        ]
        surnames = [
            "Müller","Meier", "Schmid", "Keller", "Weber", "Huber",
            "Schneider", "Brunner", "Zimmermann","Fässler","Bollinger",
            "Favre", "Rochat","Dubois","Dupont","Bernasconi","Cattaneo",
            "Fontana","Bianchi","Colombo",
        ]

        roles_by_dept = {
            Department.ENGINEERING: [
                "Backend Engineer",
                "Frontend Engineer",
                "Platform Engineer",
                "QA Engineer", 
            ],
            Department.DATA: [
                "Data Analyst",
                "Data Engineer",
                "ML Engineer",
                "Analytics Engineer",
            ],
            Department.FINANCE: [
                "Financial Analyst",
                "Controller",
                "FP&A Specialist",
                "Accountant",
            ],
            Department.PRODUCT: [
                "Product Manager",
                "Associate Product Manager",
                "Product Designer",
                "Technical PM",
            ],
            Department.PEOPLE: [
                "HR Business Partner",
                "Talent Acquisition Partner",
                "People Operations Specialist",
                "Compensation Specialist",
            ],
        }

        skills_by_dept = {
            Department.ENGINEERING:[
                "Python", "TypeScript", "Django", "PostgreSQL",
                "Docker", "Kubernetes", "Git", "REST APIs",
            ],
            Department.DATA: [
                "SQL", "Python", "R", "Tableau", "Snowflake",
                "Spark", "Airflow", "MLflow", "Statistics",
            ],
            Department.PRODUCT: [
                "Roadmapping", "User Research", "SQL", "A/B Testing",
                "Figma", "Stakeholder Alignment", "Analytics", "Team Management",
            ],
            Department.FINANCE: [
                "Excel", "Financial Modelling", "SQL", "Forecasting",
                "IFRS", "Budgeting", "Variance Analysis", "SAP",
            ],
            Department.PEOPLE: [
                "Stakeholder Coaching", "Hiring", "Onboarding", "Workday",
                "Policy & Compliance", "Compensation", "Conflict Resolution", "People Analytics",
            ],
        }

        seniority_config = {
            Seniority.JUNIOR: {
                "salary_min": 90_000,
                "salary_max": 115_000,
                "bonus_min": 0.05,
                "bonus_max": 0.08,
                "base_fit": 50,
            },
            Seniority.MID: {
                "salary_min": 110_000,
                "salary_max": 145_000,
                "bonus_min": 0.08,
                "bonus_max": 0.12,
                "base_fit": 60,
            },
            Seniority.SENIOR: {
                "salary_min": 140_000,
                "salary_max": 185_000,
                "bonus_min": 0.10,
                "bonus_max": 0.15,
                "base_fit": 70,
            },
            Seniority.LEAD: {
                "salary_min": 175_000,
                "salary_max": 220_000,
                "bonus_min": 0.12,
                "bonus_max": 0.20,
                "base_fit": 75,
            },
        }

        departments = list(roles_by_dept.keys())
        seniorities = [
            Seniority.JUNIOR,
            Seniority.MID,
            Seniority.SENIOR,
            Seniority.LEAD,
        ]
        seniority_weights = [25,35,28,12]
        families = [
            Family.SINGLE,
            Family.PARTNER,
            Family.PARTNER_CHILDREN,
        ]
        family_weights = [50,30,20]
        notice_options = [4,8,12]
        start_date = date(2026,12,22)

        fieldnames = [
            "employee_id",
            "first_name",
            "last_name",
            "department",
            "seniority",
            "family",
            "role",
            "salary_chf",
            "bonus_chf",
            "children",
            "skills",
            "fit_score",
            "available_from",
            "notice_weeks",
            "swiss_tax_override_chf",
        ]

        rows = []
        for i in range(1, count+1):
            employee_id = f"E{i:03d}"
            first_name = rng.choice(first_names)
            last_name = rng.choice(surnames)
            
            department = rng.choice(departments)
            role = rng.choice(roles_by_dept[department])
            
            seniority = rng.choices(seniorities, weights=seniority_weights, k=1)[0]
            cfg = seniority_config[seniority]
            
            family = rng.choices(families, weights=family_weights, k=1)[0]
            children = rng.randint(1,3) if family == Family.PARTNER_CHILDREN else 0
            
            raw_salary = rng.randint(cfg["salary_min"], cfg["salary_max"])
            salary_chf = int(round(raw_salary / 1000) * 1000)

            bonus_pct = rng.uniform(cfg["bonus_min"], cfg["bonus_max"])
            bonus_chf = int(round((salary_chf * bonus_pct) / 100) * 100)

            raw_fit = cfg["base_fit"] + rng.randint(-15, 20)
            fit_score = max(0, min(100, raw_fit))

            available_from = start_date + timedelta(days=rng.randint(0,90))
            notice_weeks = rng.choice(notice_options)

            pool = skills_by_dept[department]
            skill_count = rng.randint(2, min(4, len(pool)))
            skills = ";".join(rng.sample(pool, k=skill_count))

            rows.append(
                {
                    "employee_id": employee_id,
                    "first_name": first_name,
                    "last_name": last_name,
                    "department": department,
                    "seniority": seniority,
                    "family": family,
                    "role": role,
                    "salary_chf": salary_chf,
                    "bonus_chf": bonus_chf,
                    "children": children,
                    "skills": skills,
                    "fit_score": fit_score,
                    "available_from": available_from.isoformat(),
                    "notice_weeks": notice_weeks,
                    "swiss_tax_override_chf": "",
                }
            )

        out_file = Path(out_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)

        with out_file.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        self.stdout.write(
            self.style.SUCCESS(f"Generated {count} employees at {out_file}")
        )