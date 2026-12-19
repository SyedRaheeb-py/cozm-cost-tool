from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from collections.abc import Iterable

from .immigration import immigration_cost_for_employee
from .models import Employee
from .calculator import chf_to_gbp, build_cost_table_result, PENNY, GrossUpConvergenceError, CostTableResult, build_benefits
from .rules import MONTHLY_HOUSING_GBP, swiss_tax_for

@dataclass(frozen=True)
class Assumptions:
    exchange_rate_chf_per_gbp: Decimal = Decimal("1.1000")
    relocation_allowance_chf: Decimal = Decimal("5000.00")
    moving_costs_gbp: Decimal = Decimal("6000.00")
    temporary_housing_gbp: Decimal = Decimal("4000.00")



@dataclass(frozen=True)
class PersonEstimate:
    employee: Employee
    cost_result: CostTableResult | None
    immigration_cost_gbp: Decimal
    two_year_total_gbp: Decimal | None
    multiple_of_home_pay: Decimal | None
    swiss_tax_source: str | None = None
    error: str | None = None

@dataclass(frozen=True)
class GroupEstimate:
    estimates: tuple[PersonEstimate, ...]
    year_1_total_gbp: Decimal
    year_2_total_gbp: Decimal
    two_year_total_gbp: Decimal
    immigration_total_gbp: Decimal
    component_totals_gbp: dict[str, Decimal]
    error_count: int

def employee_to_calculator_inputs(employee, assumptions: Assumptions) -> dict:
    rate = assumptions.exchange_rate_chf_per_gbp
    hypothetical_swiss_tax_chf, _ = swiss_tax_for(employee)
    housing_monthly_gbp = MONTHLY_HOUSING_GBP[employee.family]
    relocation_cash_gbp = chf_to_gbp(assumptions.relocation_allowance_chf, rate)

    benefits = build_benefits(
        housing_monthly_gbp=housing_monthly_gbp,
        relocation_gbp=relocation_cash_gbp,
        moving_gbp=assumptions.moving_costs_gbp,
        temporary_gbp=assumptions.temporary_housing_gbp,
    )
    return {
        "salary_chf": employee.salary_chf,
        "bonus_chf": employee.bonus_chf,
        "chf_per_gbp": rate,
        "hypothetical_swiss_tax_chf": hypothetical_swiss_tax_chf,
        "benefits": benefits,
    }

def _round_penny(value: Decimal) -> Decimal:
    return value.quantize(PENNY, rounding=ROUND_HALF_UP)

def estimate_group(
    employees: Iterable[Employee],
    assumptions: Assumptions,
) -> GroupEstimate:
    
    estimates: list[PersonEstimate] = []
    year_1_total = Decimal("0.00")
    year_2_total = Decimal("0.00")
    immigration_total = Decimal("0.00")
    two_year_total = Decimal("0.00")
    component_totals: dict[str, Decimal] = {}
    error_count = 0

    for employee in employees:
        immigration_cost = _round_penny(immigration_cost_for_employee(employee))
        _, tax_source = swiss_tax_for(employee)
        try:
            inputs = employee_to_calculator_inputs(employee, assumptions)
            cost_result = build_cost_table_result(**inputs)
        except GrossUpConvergenceError as exc:
            error_count += 1
            estimates.append(
                PersonEstimate(
                    employee=employee,
                    cost_result=None,
                    immigration_cost_gbp=immigration_cost,
                    two_year_total_gbp=None,
                    multiple_of_home_pay=None,
                    swiss_tax_source=tax_source,
                    error=str(exc),
                )
            )
            continue

        person_year_1 = _round_penny(cost_result.year_1_total_gbp + immigration_cost)
        person_year_2 = _round_penny(cost_result.year_2_total_gbp)
        person_two_year = _round_penny(person_year_1 + person_year_2)
        two_year_home_pay = cost_result.two_year_home_pay_gbp
        multiple = (
            _round_penny(person_two_year / two_year_home_pay)
            if two_year_home_pay > Decimal("0")
            else Decimal("0.00")
        )

        estimates.append(
            PersonEstimate(
                employee=employee,
                cost_result=cost_result,
                immigration_cost_gbp=immigration_cost,
                two_year_total_gbp=person_two_year,
                multiple_of_home_pay=multiple,
                swiss_tax_source=tax_source,
            )
        )

        year_1_total = _round_penny(year_1_total + person_year_1)
        year_2_total = _round_penny(year_2_total + person_year_2)
        immigration_total = _round_penny(immigration_total + immigration_cost)
        two_year_total = _round_penny(two_year_total + person_two_year)

        for title, amount in cost_result.component_totals().items():
            component_totals[title] = _round_penny(
                component_totals.get(title, Decimal("0.00")) + amount
            )

    if immigration_total > Decimal("0.00"):
        component_totals["Immigration"] = _round_penny(immigration_total)

    return GroupEstimate(
        estimates=tuple(estimates),
        year_1_total_gbp=year_1_total,
        year_2_total_gbp=year_2_total,
        two_year_total_gbp=two_year_total,
        immigration_total_gbp=immigration_total,
        component_totals_gbp=component_totals,
        error_count=error_count,
    )

def all_estimates() -> GroupEstimate:
    employees = list(Employee.objects.all())
    return estimate_group(employees, Assumptions())