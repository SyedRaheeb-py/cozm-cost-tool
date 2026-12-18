from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

class Department(models.TextChoices):
    ENGINEERING = "engineering", "Engineering"
    DATA = "data", "Data"
    PRODUCT = "product", "Product"
    FINANCE = "finance", "Finance"
    PEOPLE = "people", "People"

class Seniority(models.TextChoices):
    JUNIOR = "junior", "Junior"
    MID = "mid", "Mid"
    SENIOR = "senior", "Senior"
    LEAD = "lead", "Lead"

class Family(models.TextChoices):
    SINGLE = "single", "Single"
    PARTNER = "partner", "Partner"
    PARTNER_CHILDREN = "partner_children", "Partner and Children"

class Employee(models.Model):
    employee_id = models.CharField(max_length=10, unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    department = models.CharField(max_length=20, choices=Department.choices)
    seniority = models.CharField(max_length=20, choices=Seniority.choices)
    family = models.CharField(max_length=20, choices=Family.choices)
    role = models.CharField(max_length=80)
    salary_chf = models.DecimalField(max_digits=12, decimal_places=2)
    bonus_chf = models.DecimalField(max_digits=12, decimal_places=2)
    children = models.PositiveSmallIntegerField(default=0)
    skills = models.CharField(max_length=200, help_text="Semicolon-separated skills, e.g. Python;SQL;Django")
    fit_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    available_from = models.DateField()
    notice_weeks = models.PositiveSmallIntegerField()
    swiss_tax_override_chf = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["employee_id"]

    def __str__(self):
        return f"{self.employee_id} - {self.full_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def skills_list(self):
        return [s.strip() for s in self.skills.split(";") if s.strip()]

    @property
    def dependants(self):
        has_partner = 1 if self.family in (Family.PARTNER, Family.PARTNER_CHILDREN) else 0
        return has_partner + self.children

