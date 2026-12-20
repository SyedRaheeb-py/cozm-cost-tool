from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote

PENNY = Decimal("0.01")

@dataclass(frozen=True)
class TaxBand:
    """
    TaxBand represent the UK income tax bands on taxable income.
    None for upper_taxable_income means no upper limit.
    """
    name: str
    upper_taxable_income: Decimal | None
    rate: Decimal

TAX_YEAR = "2026/27"
PERSONAL_ALLOWANCE = Decimal("12570")

TAPER_THRESHOLD = Decimal("100000")
TAPER_RATE_PER_POUND = Decimal("0.5")

INCOME_TAX_BANDS: list[TaxBand] = [
    TaxBand(
        name="Basic rate",
        upper_taxable_income= Decimal("37700"),
        rate = Decimal("0.20"),
    ),
    TaxBand(
        name="Higher rate",
        upper_taxable_income=Decimal("125140"),
        rate=Decimal("0.40"),
    ),
    TaxBand(
        name="Additional rate",
        upper_taxable_income=None,
        rate=Decimal("0.45"),
    ),
]
SWISS_AHV_IV_EO_EMPLOYEE_RATE = Decimal("0.053")

SWISS_ALV_EMPLOYEE_RATE = Decimal("0.011")
SWISS_ALV_CEILING_CHF = Decimal("148200")

RELOCATION_EXEMPTION_GBP = Decimal("8000")
GROSS_UP_TOLERANCE_GBP = Decimal("0.01")
GROSS_UP_MAX_ROUNDS = 100

@dataclass(frozen=True)
class Source:
    label: str
    url: str
    highlight: str = ""

    @property
    def cited_url(self) -> str:
        if not self.highlight:
            return self.url
        encoded = quote(self.highlight, safe="").replace("-", "%2D")
        return f"{self.url}#:~:text={encoded}"

PERSONAL_ALLOWANCE_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    url="https://www.gov.uk/income-tax-rates", 
    highlight="The standard Personal Allowance is £12,570",
)

TAPER_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    url="https://www.gov.uk/income-tax-rates",
    highlight="goes down by £1 for every £2",
)

ADDITIONAL_RATE_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    url="https://www.gov.uk/income-tax-rates",
    highlight="over £125,140",
)

INCOME_TAX_BANDS_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    url="https://www.gov.uk/income-tax-rates",
    highlight="£12,571 to £50,270",
)
PAYE72028_SOURCE = Source(
    label="HMRC PAYE72028",
    url="https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye72028",
    highlight="puts the employee in broadly the same position",
)
HS212_SOURCE = Source(
    label="HMRC HS212: Tax equalisation",
    url="https://www.gov.uk/government/publications/tax-equalisation-hs212-self-assessment-helpsheet/tax-equalisation-2026-hs212",
    highlight="The employer undertakes to meet UK Income Tax",
)
SWISS_SOCIAL_SECURITY_RATES_SOURCE = Source(
    label="Swiss social security contributions (PDF)",
    url="https://sozialversicherungen.admin.ch/de/d/6877/download#page=1",
    highlight="",
)
SWISS_ALV_SOURCE = Source(
    label="Swiss social security contributions (PDF)",
    url="https://sozialversicherungen.admin.ch/de/d/6877/download#page=1",
    highlight="",
)
ESTV_CALCULATOR_SOURCE = Source(
    label="ESTV Swiss tax calculator",
    url="https://swisstaxcalculator.estv.admin.ch/",
    highlight="",
)
RELOCATION_EXEMPTION_SOURCE = Source(
    label="GOV.UK: relocation, what's exempt",
    url="https://www.gov.uk/expenses-and-benefits-relocation/whats-exempt",
    highlight="Some relocation costs up to £8,000 are exempt",
)
LIVING_ACCOMMODATION_SOURCE = Source(
    label="GOV.UK: living accommodation valuation",
    url="https://www.gov.uk/expenses-and-benefits-accommodation/work-out-the-value",
    highlight="or the rent you pay",
)
RELOCATION_REPORTING_SOURCE = Source(
    label="GOV.UK: relocation, what to report and pay",
    url="https://www.gov.uk/expenses-and-benefits-relocation/what-to-report-and-pay",
    highlight="Qualifying costs over £8,000",
)
RELOCATION_CASH_SOURCE = Source(
    label="HMRC EIM03139",
    url="https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03139",
    highlight="which should be subject to PAYE",
)
UK_EMPLOYER_NIC_SOURCE = Source(
    label="GOV.UK: Employer rates and thresholds 2026 to 2027",
    url="https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027",
)
NIM33670_SOURCE = Source(
    label="HMRC NIM33670",
    url="https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim33670",
    highlight="as they are not subject to UK social security legislation",
)
NIM16455_SOURCE = Source(
    label="HMRC NIM16455",
    url="https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim16455",
    highlight="continue to pay contributions in the Home State",
)
UK_CLASS_1A_NIC_SOURCE = Source(
    label="GOV.UK: CWG5 Class 1A National Insurance",
    url="https://www.gov.uk/government/publications/cwg5-class-1a-national-insurance-contributions-on-benefits-in-kind/2026-class-1a-national-insurance-contributions-on-benefits-in-kind-termination-payments-and-sporting-testimonial-payments",
)
PDA1_SWITZERLAND_SOURCE = Source(
    label="GOV.UK: PDA1 / working in the UK from Switzerland or EEA",
    url="https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland",
    highlight="Norway, or Switzerland if you have been issued with a certificate of coverage",
)

SWISS_TAX_POINTS: dict[str, tuple[tuple[Decimal, Decimal], ...]] = {
    "single": (
        (Decimal("90000"), Decimal("9658")),
        (Decimal("100000"), Decimal("11848")),
        (Decimal("130000"), Decimal("18647")),
        (Decimal("170000"), Decimal("29578")),
        (Decimal("200000"), Decimal("39042")),
        (Decimal("220000"), Decimal("45490")),
        (Decimal("260000"), Decimal("59553")),
    ),
    "partner": (
        (Decimal("90000"), Decimal("6691")),
        (Decimal("100000"), Decimal("8269")),
        (Decimal("130000"), Decimal("13572")),
        (Decimal("170000"), Decimal("22478")),
        (Decimal("200000"), Decimal("31052")),
        (Decimal("220000"), Decimal("37164")),
        (Decimal("260000"), Decimal("49721")),
    ),
    "partner_children": (
        (Decimal("90000"), Decimal("4652")),
        (Decimal("100000"), Decimal("6164")),
        (Decimal("130000"), Decimal("11102")),
        (Decimal("170000"), Decimal("19516")),
        (Decimal("200000"), Decimal("27753")),
        (Decimal("220000"), Decimal("33637")),
        (Decimal("260000"), Decimal("46193")),
    ),
}

ESTV_TAX_ESTIMATE_SOURCE = Source(
    label="ESTV Swiss tax calculator (estimate from sample results, Zurich 2026)",
    url = ESTV_CALCULATOR_SOURCE.url,
    highlight=ESTV_CALCULATOR_SOURCE.highlight,
)

MONTHLY_HOUSING_GBP: dict[str, Decimal] = {
    "single": Decimal("2500"),
    "partner": Decimal("3000"),
    "partner_children": Decimal("3800"),
}

HOUSING_ASSUMPTION = (
    "Assumed typical central London 1/2/3-bed monthly rents "
    "(Single £2,500, Partner £3,000, Partner and children £3,800)"
)

SWISS_TAX_PARTNER_ASSUMPTION = (
    "Partner family status is mapped to the married ESTV tax estimate table "
    "as a working assumption."
)

def estimate_swiss_tax(gross_chf: Decimal | int | float | str, family: str) -> Decimal:
    gross = Decimal(str(gross_chf))
    if gross <= 0:
        raise ValueError("gross_chf must be greater than 0")

    points = SWISS_TAX_POINTS.get(family)
    if not points:
        raise ValueError(f"Unsupported family value: {family}")

    rates = [(g, t/g) for g,t in points]

    if gross <= rates[0][0]:
        rate = rates[0][1]
    elif gross >= rates[-1][0]:
        rate = rates[-1][1]
    else:
        rate = rates[-1][1]
        for (g0,r0), (g1, r1) in zip(rates, rates[1:]):
            if g0 <= gross <= g1:
                fraction = (gross - g0) / (g1 - g0)
                rate = r0 + (r1 - r0) * fraction
                break

    return (gross * rate).quantize(PENNY, rounding=ROUND_HALF_UP)

def swiss_tax_for(employee) -> tuple[Decimal, str]:
    if employee.swiss_tax_override_chf is not None:
        return employee.swiss_tax_override_chf, "provided"
    gross_chf = employee.salary_chf + employee.bonus_chf
    return estimate_swiss_tax(gross_chf, employee.family), "estimate"

