from .rules import INCOME_TAX_BANDS, PERSONAL_ALLOWANCE, TAPER_RATE_PER_POUND, TAPER_THRESHOLD
from decimal import Decimal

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


