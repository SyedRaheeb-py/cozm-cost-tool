from .rules import INCOME_TAX_BANDS, PERSONAL_ALLOWANCE, TAPER_RATE_PER_POUND, TAPER_THRESHOLD
from decimal import Decimal, ROUND_HALF_UP
from .rules import SWISS_AHV_IV_EO_EMPLOYEE_RATE, SWISS_ALV_CIELING_CHF, SWISS_ALV_EMPLOYEE_RATE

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

def calculate_swiss_social_security(salary_chf: Decimal) -> tuple[Decimal, Decimal]:
    """
    This function returns the employee's AHV/IV/EO and the ALV contributions for a Swiss salary.
    """
    ahv_io_eo = salary_chf * SWISS_AHV_IV_EO_EMPLOYEE_RATE
    capped_alv_income = min(max(Decimal("0"), salary_chf), SWISS_ALV_CIELING_CHF) * SWISS_ALV_EMPLOYEE_RATE
    return (ahv_io_eo, capped_alv_income)

