from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.utils.html import format_html

from .calculator import BenefitItem, chf_to_gbp
from .rules import ESTV_CALCULATOR_SOURCE

COUNTRY_CHOICES = [
    ("CH", "Switzerland"),
    ("GB", "United Kingdom"),
]

AMOUNT_MAX_DIGITS = 14
AMOUNT_DECIMAL_PLACE = 2

RATE_MAX_DIGITS = 12
RATE_DECIMAL_PLACES = 4

def validate_positive(value: Decimal) -> None:
    if value is None or value <= Decimal("0"):
        raise ValidationError("Enter a value greater than 0.")

class AssignmentCostForm(forms.Form):
    home_country = forms.ChoiceField(
        label="Home country",
        choices=COUNTRY_CHOICES,
        initial="CH",
        help_text="Where the employee is employed and paid today",
        error_messages={"required": "Select the home country"},
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    host_country = forms.ChoiceField(
        label="Host country",
        choices=COUNTRY_CHOICES,
        initial="GB",
        help_text="Where the assignment takes place",
        error_messages={"required": "Select the host country"},
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    annual_salary_chf = forms.DecimalField(
        label="Annual salary",
        initial=Decimal("150000.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[validate_positive],
        help_text="Gross yearly salary in the home country",
        error_messages={
            "required": "Enter the annual salary in CHF.",
            "invalid": "Enter a valid annual salary in CHF.",
            "max_digits": "Enter a realistic annual salary in CHF.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    annual_bonus_chf = forms.DecimalField(
        label="Annual bonus",
        initial=Decimal("20000.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Gross yearly bonus",
        error_messages={
            "required": "Enter the annual bonus in CHF (or 0).",
            "invalid": "Enter a valid annual bonus in CHF.",
            "min_value": "Annual bonus cannot be negative.",
            "max_digits": "Enter a realistic annual bonus in CHF.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    exchange_rate_chf_per_gbp = forms.DecimalField(
        label="Exchange rate",
        initial=Decimal("1.1000"),
        max_digits=RATE_MAX_DIGITS,
        decimal_places=RATE_DECIMAL_PLACES,
        validators=[validate_positive],
        help_text="Used for every CHF to GBP conversion",
        error_messages={
            "required": "Enter the exchange rate in CHF per £1.",
            "invalid": "Enter a valid positive exchange rate.",
            "max_digits": "Enter a realistic exchange rate.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    hypothetical_swiss_tax_chf = forms.DecimalField(
        label="Hypothetical Swiss income tax",
        initial=Decimal("29578.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text=format_html(
            'From the <a href="{}" target="_blank" rel="noopener noreferrer">ESTV calculator</a>; '
            "re-run it if salary or bonus changes",
            ESTV_CALCULATOR_SOURCE.url,
        ),
        error_messages={
            "required": "Enter the hypothetical Swiss income tax in CHF (or 0).",
            "invalid": "Enter a valid hypothetical Swiss income tax in CHF.",
            "min_value": "Hypothetical Swiss income tax cannot be negative.",
            "max_digits": "Enter a realistic hypothetical Swiss income tax amount.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    london_housing_monthly_gbp = forms.DecimalField(
        label="London housing",
        initial=Decimal("3000.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Rent paid by the employer to the landlord, both years",
        error_messages={
            "required": "Enter the monthly London housing cost in £ (or 0).",
            "invalid": "Enter a valid monthly London housing cost in £.",
            "min_value": "Monthly housing cost cannot be negative.",
            "max_digits": "Enter a realistic monthly housing cost.",
        },
        widget=forms.NumberInput(attrs={"class":"form-control", "step": "any"}),
    )
    relocation_allowance_chf = forms.DecimalField(
        label="Relocation allowance",
        initial=Decimal("5000.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Cash paid to the employee, year 1 only",
        error_messages={
            "required": "Enter the relocation allowance in CHF (or 0).",
            "invalid": "Enter a valid relocation allowance in CHF.",
            "min_value": "Relocation allowance cannot be negative.",
            "max_digits": "Enter a realistic relocation allowance.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    moving_costs_gbp = forms.DecimalField(
        label="Moving costs",
        initial=Decimal("6000.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Flights and shipping paid by the employer, year 1 only",
        error_messages={
            "required": "Enter the moving costs in £ (or 0).",
            "invalid": "Enter a valid moving costs amount in £.",
            "min_value": "Moving costs cannot be negative.",
            "max_digits": "Enter a realistic moving costs amount.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    temporary_housing_gbp = forms.DecimalField(
        label="Temporary housing",
        initial=Decimal("4000.00"),
        max_digits=AMOUNT_MAX_DIGITS,
        decimal_places=AMOUNT_DECIMAL_PLACE,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Serviced apartment for the first weeks, year 1 only",
        error_messages={
            "required": "Enter the temporary housing cost in £ (or 0).",
            "invalid": "Enter a valid temporary housing cost in £.",
            "min_value": "Temporary housing cost cannot be negative.",
            "max_digits": "Enter a realistic temporary housing cost.",
        },
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )

    def clean(self) -> dict:
        cleaned_data = super().clean()
        home_country = cleaned_data.get("home_country")
        host_country = cleaned_data.get("host_country")

        if home_country and host_country:
            if (home_country, host_country) != ("CH", "GB"):
                raise ValidationError("Only Switzerland to United Kingdom assignments are supported in this version.")
        return cleaned_data

def cleaned_data_to_calculator_inputs(cleaned_data: dict) -> dict:
    """
    Converts validated AssignmentCostForm cleaned_data into arguments for build_cost_table_result.
    """
    rate = cleaned_data["exchange_rate_chf_per_gbp"]
    annual_housing_gbp = cleaned_data["london_housing_monthly_gbp"] * Decimal("12")
    relocation_cash_gbp = chf_to_gbp(cleaned_data["relocation_allowance_chf"], rate)

    benefits = [
        BenefitItem(
            name="Housing allowance",
            annual_amount_gbp=annual_housing_gbp,
            years=(1,2),
            kind="rent_to_landlord",
        ),
        BenefitItem(
            name="Relocation cash allowance",
            annual_amount_gbp=relocation_cash_gbp,
            years=(1,),
            kind="cash_to_employee",
        ),
        BenefitItem(
            name="Moving costs",
            annual_amount_gbp=cleaned_data["moving_costs_gbp"],
            years=(1,),
            kind="qualifying_relocation",
        ),
        BenefitItem(
            name="Temporary housing",
            annual_amount_gbp=cleaned_data["temporary_housing_gbp"],
            years=(1,),
            kind="qualifying_relocation",
        ),
    ]

    return {
        "salary_chf": cleaned_data["annual_salary_chf"],
        "bonus_chf": cleaned_data["annual_bonus_chf"],
        "chf_per_gbp": rate,
        "hypothetical_swiss_tax_chf": cleaned_data["hypothetical_swiss_tax_chf"],
        "benefits": benefits,
    }