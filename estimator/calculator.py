from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from collections.abc import Iterable
from .rules import (
    INCOME_TAX_BANDS, 
    PERSONAL_ALLOWANCE,
    PERSONAL_ALLOWANCE_SOURCE,
    TAPER_RATE_PER_POUND, 
    TAPER_THRESHOLD, 
    SWISS_AHV_IV_EO_EMPLOYEE_RATE, 
    SWISS_ALV_CEILING_CHF, 
    SWISS_ALV_EMPLOYEE_RATE, 
    RELOCATION_EXEMPTION_GBP, 
    GROSS_UP_TOLERANCE_GBP,
    GROSS_UP_MAX_ROUNDS,
    ESTV_CALCULATOR_SOURCE,
    NIM16455_SOURCE,
    PAYE72028_SOURCE,
    PDA1_SWITZERLAND_SOURCE,
    SWISS_SOCIAL_SECURITY_RATES_SOURCE,
    RELOCATION_REPORTING_SOURCE,
    LIVING_ACCOMMODATION_SOURCE,
    RELOCATION_EXEMPTION_SOURCE,
    Source,
    HS212_SOURCE,
    RELOCATION_CASH_SOURCE,
    ADDITIONAL_RATE_SOURCE,
    TAPER_SOURCE,
)

PENNY = Decimal("0.01")

BENEFIT_EXPLANATIONS: dict[str, str] = {
    "Housing allowance": (
        "Rent the employer pays for the London home. It is a taxable benefit in kind, "
        "valued at the rent paid, so it is added to taxable income before the gross-up."
    ),
    "Relocation cash allowance": (
        "Cash paid to the employee for the move. A cash allowance is taxed like salary, "
        "so all of it is taxable and goes into the gross-up."
    ),
    "Moving costs": (
        "Flights and shipping the employer pays directly. Qualifying relocation costs "
        "are tax-free up to £8,000 per move."
    ),
    "Temporary housing": (
        "Short-term accommodation for the first weeks. It shares the same £8,000 "
        "relocation exemption as moving costs, so only the part above what is left of "
        "the £8,000 is taxable."
    ),
}

def calculate_personal_allowance(income: Decimal) -> Decimal:
    """
    Calculates the remaining personal allowance for a given income, tapering above £100,000
    and clamping at £0.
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
    source: Source
    cost_gbp: Decimal
    exempt_amount_gbp: Decimal

def build_benefits(
    housing_monthly_gbp: Decimal,
    relocation_gbp: Decimal,
    moving_gbp: Decimal,
    temporary_gbp: Decimal,
) -> list[BenefitItem]:
    annual_housing_gbp = housing_monthly_gbp * Decimal("12")
    return [
        BenefitItem(
            name="Housing allowance",
            annual_amount_gbp=annual_housing_gbp,
            years=(1,2),
            kind="rent_to_landlord",
        ),
        BenefitItem(
            name="Relocation cash allowance",
            annual_amount_gbp=relocation_gbp,
            years=(1,),
            kind="cash_to_employee",
        ),
        BenefitItem(
            name="Moving costs",
            annual_amount_gbp=moving_gbp,
            years=(1,),
            kind="qualifying_relocation",
        ),
        BenefitItem(
            name="Temporary housing",
            annual_amount_gbp=temporary_gbp,
            years=(1,),
            kind="qualifying_relocation",
        ),
    ]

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
                    source=RELOCATION_CASH_SOURCE,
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
                    source=LIVING_ACCOMMODATION_SOURCE,
                    exempt_amount_gbp=Decimal("0"),
                    cost_gbp=amount
                )
            )
        elif benefit.kind == "qualifying_relocation":
            exempt_amount = min(amount, max(Decimal("0"), remaining_exemption))
            remaining_exemption -= exempt_amount
            taxable_excess = max(Decimal("0"), amount - exempt_amount)
            if taxable_excess > Decimal("0"):
                evaluated.append(
                    TaggedBenefit(
                        name=benefit.name,
                        tag="taxable benefit in kind",
                        taxable_amount_gbp=taxable_excess,
                        source=RELOCATION_REPORTING_SOURCE,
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
                        source=RELOCATION_EXEMPTION_SOURCE,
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

@dataclass(frozen=True)
class GrossUpResult:
    tax_gbp: Decimal
    rounds: int
    history: tuple[tuple[int, Decimal, Decimal], ...]

def calculate_uk_tax_gross_up(
        income_before_uk_tax_gbp: Decimal,
        max_rounds: int = GROSS_UP_MAX_ROUNDS,
) -> GrossUpResult:
    if income_before_uk_tax_gbp <= Decimal("0"):
        return GrossUpResult(tax_gbp=Decimal("0"), rounds=0, history=())

    tax_gross_up = Decimal("0")
    history: list[tuple[int, Decimal, Decimal]] = []

    for round_num in range(1, max_rounds + 1):
        next_tax = calculate_uk_income_tax(income_before_uk_tax_gbp + tax_gross_up)
        delta = abs(next_tax - tax_gross_up)
        tax_gross_up = next_tax
        history.append((round_num, tax_gross_up, delta))
        if delta < GROSS_UP_TOLERANCE_GBP:
            return GrossUpResult(
                tax_gbp=tax_gross_up,
                rounds=round_num,
                history=tuple(history),
            )

    last_delta = history[-1][2] if history else Decimal("0")
    raise GrossUpConvergenceError(
        f"Gross-up did not converge within {max_rounds} rounds for income {income_before_uk_tax_gbp} "
        f"(last change: {last_delta}, tolerance: {GROSS_UP_TOLERANCE_GBP})."
    )

@dataclass(frozen=True)
class CostTableRow:
    """
    Represents a single row across Year 1 and Year 2 in the assignment cost table.
    """
    label: str
    year_1_gbp: Decimal
    year_2_gbp: Decimal
    tag: str = ""
    sources: tuple[Source, ...] = ()
    note: str | None = None
    explanation: str = ""
    gross_up_history_head: tuple[tuple[int, Decimal, Decimal], ...] = ()
    gross_up_history_tail: tuple[tuple[int, Decimal, Decimal], ...] = ()
    gross_up_has_ellipsis: bool = False

@dataclass(frozen=True)
class CostTableSection:
    """
    Represents one of the four sections in the cost table.
    """
    title: str
    rows: tuple[CostTableRow, ...]

@dataclass(frozen=True)
class CostTableResult:
    """
    Represents the complete two-year cost table, totals, home-pay multiple, and assumptions.
    """
    sections: tuple[CostTableSection, ...]
    year_1_total_gbp: Decimal
    year_2_total_gbp: Decimal
    two_year_total_gbp: Decimal
    multiple_of_home_pay: Decimal
    assumptions: tuple[str, ...]
    year_1_gross_up_tax_gbp: Decimal
    year_2_gross_up_tax_gbp: Decimal
    gross_up_tax_gbp: Decimal
    tax_on_tax_gbp: Decimal
    two_year_home_pay_gbp: Decimal

    def component_totals(self) -> dict[str, Decimal]:
        return {
            section.title: (
                _section_total_for_year(section, 1)
                + _section_total_for_year(section, 2)
            )
            for section in self.sections
        }

def _section_total_for_year(section: CostTableSection, year: int) -> Decimal:
    """
    Sums row values for year (1 or 2) within a section.
    """
    if year == 1:
        return sum((row.year_1_gbp for row in section.rows), Decimal("0"))
    if year == 2:
        return sum((row.year_2_gbp for row in section.rows), Decimal("0"))
    raise ValueError(f"Unsupported year: {year}")

def _year_net_income_before_uk_tax(
    home_pay_gbp: Decimal,
    hypothetical_swiss_tax_gbp: Decimal,
    hypothetical_swiss_social_security_gbp: Decimal,
    taxable_benefits_gbp: Decimal,
) -> Decimal:
    """
    Computes I = home pay minus hypothetical Swiss tax and social security plus taxable benefits.
    """
    return (home_pay_gbp - hypothetical_swiss_tax_gbp - hypothetical_swiss_social_security_gbp + taxable_benefits_gbp)

def build_cost_table_result(
    salary_chf: Decimal,
    bonus_chf: Decimal,
    chf_per_gbp: Decimal,
    hypothetical_swiss_tax_chf: Decimal,
    benefits: Iterable[BenefitItem],
) -> CostTableResult:
    """
    Builds the four-section UK/Swiss assignment cost table, totals, multiple, and assumptions.
    """
    benefits_list = list(benefits)
    gross_pay_chf = salary_chf + bonus_chf

    home_pay_gbp = chf_to_gbp(gross_pay_chf, chf_per_gbp)
    home_pay_section = CostTableSection(
        title="Home pay",
        rows=(
            CostTableRow(
                label="Salary and bonus (GBP)",
                year_1_gbp=home_pay_gbp,
                year_2_gbp=home_pay_gbp,
                tag="",
                sources=(),
                explanation="Annual Swiss salary plus bonus converted from CHF to GBP at the exchange rate and rounded to the nearest penny.",
            ),
        ),
    )

    tagged_y1, remaining_cap_y1 = evaluate_benefits(benefits_list, year=1)
    tagged_y2, _ = evaluate_benefits(
        benefits_list,
        year=2,
        remaining_relocation_exemption=remaining_cap_y1,
    )

    by_name_y1 = {item.name: item for item in tagged_y1}
    by_name_y2 = {item.name: item for item in tagged_y2}
    ordered_benefit_names: list[str] = []
    for item in tagged_y1:
        if item.name not in ordered_benefit_names:
            ordered_benefit_names.append(item.name)
    for item in tagged_y2:
        if item.name not in ordered_benefit_names:
            ordered_benefit_names.append(item.name)

    benefit_rows: list[CostTableRow] = []
    taxable_benefits_y1 = Decimal("0")
    taxable_benefits_y2 = Decimal("0")

    for name in ordered_benefit_names:
        b1 = by_name_y1.get(name)
        b2 = by_name_y2.get(name)

        cost_y1 = b1.cost_gbp if b1 is not None else Decimal("0")
        cost_y2 = b2.cost_gbp if b2 is not None else Decimal("0")

        exempt_y1 = b1.exempt_amount_gbp if b1 is not None else Decimal("0")
        taxable_y1 = b1.taxable_amount_gbp if b1 is not None else Decimal("0")
        exempt_y2 = b2.exempt_amount_gbp if b2 is not None else Decimal("0")
        taxable_y2 = b2.taxable_amount_gbp if b2 is not None else Decimal("0")

        if b1 is not None:
            taxable_benefits_y1 += b1.taxable_amount_gbp
        if b2 is not None:
            taxable_benefits_y2 += b2.taxable_amount_gbp
        
        note = ""
        if exempt_y1 > Decimal("0") and taxable_y1 > Decimal("0"):
            note = f"£{exempt_y1:,.2f} exempt, £{taxable_y1:,.2f} taxable"
        elif exempt_y2 > Decimal("0") and taxable_y2 > Decimal("0"):
            note = f"£{exempt_y2:,.2f} exempt, £{taxable_y2:,.2f} taxable"

        primary = b1 if b1  is not None else b2
        assert primary is not None 
        benefit_rows.append(
            CostTableRow(
                label=name,
                year_1_gbp=cost_y1,
                year_2_gbp=cost_y2,
                tag=primary.tag,
                sources=(primary.source,),
                note=note,
                explanation=BENEFIT_EXPLANATIONS.get(name, ""),
            )
        )

    benefits_section = CostTableSection(
        title="Assignment benefits",
        rows=tuple(benefit_rows),
    )

    ahv_iv_eo_chf, alv_chf = calculate_swiss_social_security(gross_pay_chf)
    swiss_social_sec_chf = ahv_iv_eo_chf + alv_chf
    swiss_social_sec_gbp = chf_to_gbp(swiss_social_sec_chf, chf_per_gbp)
    hypothetical_swiss_tax_gbp = chf_to_gbp(hypothetical_swiss_tax_chf, chf_per_gbp)

    i_year_1 = _year_net_income_before_uk_tax(
        home_pay_gbp=home_pay_gbp,
        hypothetical_swiss_tax_gbp=hypothetical_swiss_tax_gbp,
        hypothetical_swiss_social_security_gbp=swiss_social_sec_gbp,
        taxable_benefits_gbp=taxable_benefits_y1,
    )
    i_year_2 = _year_net_income_before_uk_tax(
        home_pay_gbp=home_pay_gbp,
        hypothetical_swiss_tax_gbp=hypothetical_swiss_tax_gbp,
        hypothetical_swiss_social_security_gbp=swiss_social_sec_gbp,
        taxable_benefits_gbp=taxable_benefits_y2,
    )

    gross_up_y1 = calculate_uk_tax_gross_up(i_year_1)
    gross_up_y2 = calculate_uk_tax_gross_up(i_year_2)
    hist_y1 = gross_up_y1.history
    if len(hist_y1) > 7:
        hist_head = hist_y1[:5]
        hist_tail = hist_y1[-2:]
        hist_ellipsis = True
    else:
        hist_head = hist_y1
        hist_tail = ()
        hist_ellipsis = False

    uk_tax_and_charges_section = CostTableSection(
        title="UK tax and employer charges",
        rows=(
            CostTableRow(
                label="Grossed-up UK income tax (T)",
                year_1_gbp=gross_up_y1.tax_gbp,
                year_2_gbp=gross_up_y2.tax_gbp,
                tag="",
                sources=(HS212_SOURCE, PAYE72028_SOURCE, ADDITIONAL_RATE_SOURCE, TAPER_SOURCE),
                note="grossed up iteratively via PAYE72028. Includes Personal Allowance and tax bands.",
                explanation="Year 1 gross-up: your employer pays this tax for you, and that payment is itself taxable, so we repeat the calculation until it settles.",
                gross_up_history_head=hist_head,
                gross_up_history_tail=hist_tail,
                gross_up_has_ellipsis=hist_ellipsis,
            ),
            CostTableRow(
                label="UK employer National Insurance",
                year_1_gbp=Decimal("0"),
                year_2_gbp=Decimal("0"),
                tag="",
                sources=(PDA1_SWITZERLAND_SOURCE,),
                note="not applicable: Swiss scheme under PDA1",
                explanation="No UK employer National Insurance applies while covered by a Swiss PDA1 certificate.",
            ),
            CostTableRow(
                label="UK Class 1A National Insurance",
                year_1_gbp=Decimal("0"),
                year_2_gbp=Decimal("0"),
                tag="",
                sources=(NIM16455_SOURCE,),
                note="not applicable: Swiss scheme under PDA1",
                explanation="No UK Class 1A National Insurance applies under the Swiss social security exception.",
            ),
            CostTableRow(
                label="Swiss employee social security (PDA1)",
                year_1_gbp=swiss_social_sec_gbp,
                year_2_gbp=swiss_social_sec_gbp,
                tag="",
                sources=(SWISS_SOCIAL_SECURITY_RATES_SOURCE,),
                explanation="AHV/IV/EO (5.3%) plus ALV (1.1% up to the CHF 148,200 ceiling) converted to GBP.",
            ),
        ),
    )

    deductions_section = CostTableSection(
        title="Deductions",
        rows=(
            CostTableRow(
                label="Hypothetical Swiss income tax",
                year_1_gbp=-hypothetical_swiss_tax_gbp,
                year_2_gbp=-hypothetical_swiss_tax_gbp,
                tag="",
                sources=(ESTV_CALCULATOR_SOURCE,),
                explanation=(
                    "Under tax equalisation the employee pays the Swiss income tax they "
                    "would have paid at home, deducted from their pay. The employer then "
                    "pays the actual UK tax, so this reduces the employer's cost."
                ),
            ),
            CostTableRow(
                label="Hypothetical Swiss social security",
                year_1_gbp=-swiss_social_sec_gbp,
                year_2_gbp=-swiss_social_sec_gbp,
                tag="",
                sources=(SWISS_SOCIAL_SECURITY_RATES_SOURCE,),
                explanation=(
                    "The employee's own Swiss contributions (AHV/IV/EO and ALV), "
                    "deducted from their pay as they would be at home. This offsets the "
                    "Swiss social security row above, which the employer pays to "
                    "Switzerland under the PDA1."
                ),
            ),
        ),
    )

    sections = (
        home_pay_section,
        benefits_section,
        uk_tax_and_charges_section,
        deductions_section,
    )

    year_1_total = sum((_section_total_for_year(sec, 1) for sec in sections), Decimal("0"))
    year_2_total = sum((_section_total_for_year(sec, 2) for sec in sections), Decimal("0"))
    two_year_total = year_1_total + year_2_total
    two_years_home_pay = home_pay_gbp * Decimal("2")
    multiple = (
        (two_year_total / two_years_home_pay).quantize(PENNY, rounding=ROUND_HALF_UP)
        if two_years_home_pay > Decimal("0")
        else Decimal("0")
    )
    assumptions = (
        "England income tax rates and thresholds (London) apply.",
        "2026/27 tax rates and thresholds are used for both Year 1 and Year 2.",
        "Adjusted net income equals employment income.",
        "CHF 5,000 cash relocation allowance is treated as taxable cash.",
        "Temporary housing is treated as qualifying relocation within the shared £8,000 cap.",
        "Hypothetical Swiss tax is the ESTV calculator's 2026 result with its standard deductions; occupational pension (BVG) is left out of the hypothetical social security.",
        "Accident insurance (UVG/LAAC) is out of scope.",
        "CHF amounts are converted to GBP at the provided exchange rate and rounded half-up to the nearest penny.",
        "UK employer NI and Class 1A NI are £0 under PDA1 coverage by the Swiss social security scheme.",
        "The real Swiss employee contributions paid under the PDA1 equal the hypothetical deduction, so they cancel.",
        "The Swiss tax is entered from the ESTV calculator; re-run it if salary or bonus changes.",
    )
    gross_up_total_gbp = gross_up_y1.tax_gbp + gross_up_y2.tax_gbp
    tax_on_tax_gbp = (
        (gross_up_y1.tax_gbp - calculate_uk_income_tax(i_year_1))
        + (gross_up_y2.tax_gbp - calculate_uk_income_tax(i_year_2))
    )
    return CostTableResult(
        sections=sections,
        year_1_total_gbp=year_1_total,
        year_2_total_gbp=year_2_total,
        two_year_total_gbp=two_year_total,
        multiple_of_home_pay=multiple,
        assumptions=assumptions,
        year_1_gross_up_tax_gbp=gross_up_y1.tax_gbp,
        year_2_gross_up_tax_gbp=gross_up_y2.tax_gbp,
        gross_up_tax_gbp=gross_up_total_gbp,
        tax_on_tax_gbp=tax_on_tax_gbp,
        two_year_home_pay_gbp=two_years_home_pay,
    )