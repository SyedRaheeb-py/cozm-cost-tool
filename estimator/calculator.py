from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from collections.abc import Iterable
from .rules import (
    INCOME_TAX_BANDS, 
    PERSONAL_ALLOWANCE, 
    TAPER_RATE_PER_POUND, 
    TAPER_THRESHOLD, 
    SWISS_AHV_IV_EO_EMPLOYEE_RATE, 
    SWISS_ALV_CEILING_CHF, 
    SWISS_ALV_EMPLOYEE_RATE, 
    RELOCATION_EXEMPTION_GBP, 
    RELOCATION_EXEMPTION_URL, 
    LIVING_ACCOMMODATION_URL, 
    RELOCATION_REPORTING_URL, 
    GROSS_UP_TOLERANCE_GBP,
    GROSS_UP_MAX_ROUNDS,
)

PENNY = Decimal("0.01")

def calculate_personal_allowance(income: Decimal) -> Decimal:
    """
    This function in the calculator is to calculate the 
    remaining personal allowance in the employee's income.
    And to taper the allowance if the income is above 100,000 and never let the personal allowance go below 0.
    """
    excess_over_taper = max(Decimal("0"), income - TAPER_THRESHOLD)
    reduction = excess_over_taper * TAPER_RATE_PER_POUND
    return max(Decimal("0"), PERSONAL_ALLOWANCE - reduction)

def calculate_uk_income_tax(income: Decimal) -> Decimal:
    """
    This function in the calculator is to split the income into its own tax bands and then return the final tax.
    """
    allowance = calculate_personal_allowance(income)
    taxable_income = max(Decimal("0"), income - allowance)
    total_tax = Decimal("0")
    previous_upper = Decimal("0")
    for band in INCOME_TAX_BANDS:
        if taxable_income <= previous_upper:
            break
        if band.upper_taxable_income is None:
            band_top = taxable_income
        else:
            band_top = min(taxable_income, band.upper_taxable_income)
        
        taxable_in_band = max(Decimal("0"), band_top - previous_upper)
        total_tax += taxable_in_band * band.rate
        previous_upper = band_top
    return total_tax

def chf_to_gbp(amount_chf: Decimal, chf_per_gbp: Decimal) -> Decimal:
    """
    This function takes in a amount in CHF (Swiss currency) and converts to GBP (UK currency) at the given currency rate
    and rounds it to the closest penny. 
    """
    convert_to_gbp = amount_chf / chf_per_gbp
    return convert_to_gbp.quantize(PENNY, rounding=ROUND_HALF_UP)

def calculate_swiss_social_security(gross_pay_chf: Decimal) -> tuple[Decimal, Decimal]:
    """
    This function returns the employee's AHV/IV/EO and the ALV contributions for a Swiss salary.
    """
    eligible_pay_chf = max(Decimal("0"), gross_pay_chf)
    ahv_iv_eo = eligible_pay_chf * SWISS_AHV_IV_EO_EMPLOYEE_RATE
    alv_base_chf = min(eligible_pay_chf, SWISS_ALV_CEILING_CHF)
    alv = alv_base_chf * SWISS_ALV_EMPLOYEE_RATE
    return (ahv_iv_eo, alv)

@dataclass(frozen=True)
class BenefitItem:
    """
    Represents a benefit or relocation payment provided to an employee across specific years.
    """
    name: str
    annual_amount_gbp: Decimal
    years: tuple[int, ...]
    kind: str

@dataclass(frozen=True)
class TaggedBenefit:
    """
    Represents the UK tax classification, taxable amount, and guidance URL for an evaluated benefit.
    """
    name: str
    tag: str
    taxable_amount_gbp: Decimal
    source_url: str
    cost_gbp: Decimal
    exempt_amount_gbp: Decimal

def evaluate_benefits(benefits: Iterable[BenefitItem], year: int, remaining_relocation_exemption: Decimal | None = None,) -> tuple[list[TaggedBenefit], Decimal]:
    """
    Evaluates active benefits for a given year, applying the shared £8,000 relocation exemption.
    """
    remaining_exemption = (
        RELOCATION_EXEMPTION_GBP if remaining_relocation_exemption is None else remaining_relocation_exemption
    )
    evaluated: list[TaggedBenefit] = []

    for benefit in benefits:
        if year not in benefit.years:
            continue
        amount = max(Decimal("0"), benefit.annual_amount_gbp)
        if benefit.kind == "cash_to_employee":
            evaluated.append(
                TaggedBenefit(
                    name=benefit.name, 
                    tag="taxable cash", 
                    taxable_amount_gbp=amount, 
                    source_url=RELOCATION_REPORTING_URL,
                    exempt_amount_gbp=Decimal("0"),
                    cost_gbp=amount
                )
            )
        elif benefit.kind == "rent_to_landlord":
            evaluated.append(
                TaggedBenefit(
                    name=benefit.name,
                    tag="taxable benefit in kind",
                    taxable_amount_gbp=amount,
                    source_url=LIVING_ACCOMMODATION_URL,
                    exempt_amount_gbp=Decimal("0"),
                    cost_gbp=amount
                )
            )
        elif benefit.kind == "qualifying_relocation":
            exempt_amount = min(amount, remaining_exemption)
            remaining_exemption -= exempt_amount
            taxable_excess = max(Decimal("0"), amount - exempt_amount)
            if taxable_excess > Decimal("0"):
                evaluated.append(
                    TaggedBenefit(
                        name=benefit.name,
                        tag="taxable benefit in kind",
                        taxable_amount_gbp=taxable_excess,
                        source_url=RELOCATION_REPORTING_URL,
                        cost_gbp=amount,
                        exempt_amount_gbp=exempt_amount,
                    )
                )
            else:
                evaluated.append(
                    TaggedBenefit(
                        name=benefit.name,
                        tag="not taxable in the UK",
                        taxable_amount_gbp=Decimal("0"),
                        source_url=RELOCATION_EXEMPTION_URL,
                        cost_gbp=amount,
                        exempt_amount_gbp=exempt_amount,
                    )
                )
        else:
            raise ValueError(f"Unsupported benefit kind: {benefit.kind}")
    return evaluated, remaining_exemption


class GrossUpConvergenceError(Exception):
    """
    Raised when the iterative UK tax gross-up does not converge within the allowed round limit.
    """

def calculate_uk_tax_gross_up(income_before_uk_tax_gbp: Decimal, max_rounds: int = GROSS_UP_MAX_ROUNDS) -> tuple[Decimal ,int]:
    """
    Iteratively solves for UK tax gross-up T where T = UKTax(I + T) and returns (T, rounds_used).
    """
    if income_before_uk_tax_gbp <= Decimal("0"):
        return(Decimal("0"), 0)
    
    tax_gross_up = Decimal("0")
    last_delta = Decimal("0")

    for round_num in range(1, max_rounds+1):
        next_tax = calculate_uk_income_tax(income_before_uk_tax_gbp + tax_gross_up)
        last_delta = abs(next_tax - tax_gross_up)
        tax_gross_up = next_tax
        if last_delta < GROSS_UP_TOLERANCE_GBP:
            return(tax_gross_up, round_num)
    
    raise GrossUpConvergenceError(
        f"Gross-up did not converge within {max_rounds} rounds for income {income_before_uk_tax_gbp} " 
        f"(last change: {last_delta}, tolerance: {GROSS_UP_TOLERANCE_GBP})."
    )