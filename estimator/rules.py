from datetime import date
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

def _encode_fragment(text:str) -> str:
    return quote(text, safe="").replace("-", "%2D")

@dataclass(frozen=True)
class Source:
    label: str
    url: str
    highlight: str = ""
    highlight_end: str = ""
    category: str = ""
    last_checked: date | None = None
    short_label: str = ""
    used_for: str = ""
    is_pdf: bool = False
    is_external_calculator: bool = False

    @property
    def quote_preview(self) -> str:
        if not self.highlight:
            return ""
        if self.highlight_end:
            return f"{self.highlight} \u2026 {self.highlight_end}"
        return self.highlight

    @property
    def cited_url(self) -> str:
        if not self.highlight or self.is_pdf or self.is_external_calculator:
            return self.url
        base = self.url.split("#", 1)[0]
        start = _encode_fragment(self.highlight)
        if self.highlight_end:
            end = _encode_fragment(self.highlight_end)
            return f"{base}#:~:text={start},{end}"
        return f"{base}#:~:text={start}"

CHECKED_ON = date(2026,12,20)

PERSONAL_ALLOWANCE_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    short_label="GOV.UK tax rates",
    url="https://www.gov.uk/income-tax-rates",
    highlight="The standard Personal Allowance is £12,570",
    highlight_end="you do not have to pay tax on",
    category="UK tax",
    last_checked=CHECKED_ON,
    used_for="Standard UK Personal Allowance before taper",
)

TAPER_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    short_label="GOV.UK taper",
    url="https://www.gov.uk/income-tax-rates",
    highlight="If you earn more than £100,000",
    highlight_end="zero if your income is £125,140 or above.",
    category="UK tax",
    last_checked=CHECKED_ON,
    used_for="Personal Allowance taper above £100,000",
)

ADDITIONAL_RATE_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    short_label="GOV.UK additional rate",
    url="https://www.gov.uk/income-tax-rates",
    highlight="Additional rate",
    highlight_end="Allowance on taxable income over £125,140.",
    category="UK tax",
    last_checked=CHECKED_ON,
    used_for="45% additional rate threshold",
)
INCOME_TAX_BANDS_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    short_label="GOV.UK tax bands",
    url="https://www.gov.uk/income-tax-rates",
    highlight="Basic rate",
    highlight_end="45%",
    category="UK tax",
    last_checked=CHECKED_ON,
    used_for="UK income tax bands",
)
PAYE72028_SOURCE = Source(
    label="HMRC PAYE72028",
    short_label="HMRC PAYE72028",
    url="https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye72028",
    highlight="When an employer reimburses",
    highlight_end="This is called ‘grossing up’. ",
    category="UK tax",
    last_checked=CHECKED_ON,
    used_for="Tax gross-up principle",
)
HS212_SOURCE = Source(
    label="HMRC HS212: Tax equalisation",
    short_label="HMRC HS212",
    url="https://www.gov.uk/government/publications/tax-equalisation-hs212-self-assessment-helpsheet/tax-equalisation-2026-hs212",
    highlight="Tax equalisation takes various forms",
    highlight_end="individual’s UK tax affairs.",
    category="UK tax",
    last_checked=CHECKED_ON,
    used_for="Employer-funded UK tax equalisation",
)
SWISS_SOCIAL_SECURITY_RATES_SOURCE = Source(
    label="Swiss social security contributions (PDF)",
    short_label="Swiss AHV/IV/EO PDF",
    url="https://sozialversicherungen.admin.ch/de/d/6877/download?version=20#page=1",
    category="Social security",
    last_checked=CHECKED_ON,
    used_for="Swiss AHV/IV/EO employee contribution rate",
    is_pdf=True,
)
SWISS_ALV_SOURCE = Source(
    label="Swiss social security contributions (PDF)",
    short_label="Swiss ALV PDF",
    url="https://sozialversicherungen.admin.ch/de/d/6877/download?version=20#page=1",
    category="Social security",
    last_checked=CHECKED_ON,
    used_for="Swiss ALV unemployment contribution rate and ceiling",
    is_pdf=True,
)
ESTV_CALCULATOR_SOURCE = Source(
    label="ESTV Swiss tax calculator",
    short_label="ESTV calculator",
    url="https://swisstaxcalculator.estv.admin.ch/",
    category="Swiss",
    last_checked=CHECKED_ON,
    used_for="Hypothetical Swiss income tax input",
    is_external_calculator=True,
)
RELOCATION_EXEMPTION_SOURCE = Source(
    label="GOV.UK: relocation, what's exempt",
    short_label="GOV.UK relocation",
    url="https://www.gov.uk/expenses-and-benefits-relocation/whats-exempt",
    highlight="Some relocation costs up to £8,000 are exempt",
    highlight_end="employee started their job",
    category="Benefits",
    last_checked=CHECKED_ON,
    used_for="£8,000 qualifying relocation exemption",
)
LIVING_ACCOMMODATION_SOURCE = Source(
    label="GOV.UK: living accommodation valuation",
    short_label="GOV.UK accommodation",
    url="https://www.gov.uk/expenses-and-benefits-accommodation/work-out-the-value",
    highlight="To work out the value of living",
    highlight_end="on where the property is.",
    category="Benefits",
    last_checked=CHECKED_ON,
    used_for="Housing benefit valuation",
)
RELOCATION_REPORTING_SOURCE = Source(
    label="GOV.UK: relocation, what to report and pay",
    short_label="GOV.UK reporting",
    url="https://www.gov.uk/expenses-and-benefits-relocation/what-to-report-and-pay",
    highlight="Qualifying costs over £8,000",
    highlight_end="on the amount above £8,000",
    category="Benefits",
    last_checked=CHECKED_ON,
    used_for="Taxable relocation excess over £8,000",
)
RELOCATION_CASH_SOURCE = Source(
    label="HMRC EIM03139",
    short_label="HMRC EIM03139",
    url="https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03139",
    highlight="The statutory exemption works in",
    highlight_end=" £8,000 limit has been reached.",
    category="Benefits",
    last_checked=CHECKED_ON,
    used_for="Cash relocation allowance PAYE treatment",
)
UK_EMPLOYER_NIC_SOURCE = Source(
    label="GOV.UK: Employer rates and thresholds 2026 to 2027",
    url="https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027",
    category="Social security",
    used_for="Employer National Insurance contributions",
    last_checked=CHECKED_ON,
    highlight="The standard employee personal",
    highlight_end="Above £125,140",
)
NIM33670_SOURCE = Source(
    label="HMRC NIM33670",
    short_label="HMRC NIM33670",
    url="https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim33670",
    highlight="Where an employed earner is paid earnings for work carried out wholly or partially outside the UK",
    highlight_end="no longer covered by the provisions in the SSA.",
    category="Social security",
    last_checked=CHECKED_ON,
    used_for="Non-UK social security scope",
)
NIM16455_SOURCE = Source(
    label="HMRC NIM16455",
    short_label="HMRC NIM16455",
    url="https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim16455",
    highlight="The exception allows a worker",
    highlight_end="NICs liability can be made is included at NIM33029.",
    category="Social security",
    last_checked=CHECKED_ON,
    used_for="Class 1A NIC exception context",
)
UK_CLASS_1A_NIC_SOURCE = Source(
    label="GOV.UK: CWG5 Class 1A National Insurance",
    url="https://www.gov.uk/government/publications/cwg5-class-1a-national-insurance-contributions-on-benefits-in-kind/2026-class-1a-national-insurance-contributions-on-benefits-in-kind-termination-payments-and-sporting-testimonial-payments",
    category="Social security",
    used_for="Class 1A NIC on taxable benefits",
    last_checked=CHECKED_ON,
)
PDA1_SWITZERLAND_SOURCE = Source(
    label="GOV.UK: PDA1 / working in the UK from Switzerland or EEA",
    short_label="GOV.UK PDA1",
    url="https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland",
    highlight="You only need to pay social security ",
    highlight_end="National Insurance in the UK.",
    category="Social security",
    last_checked=CHECKED_ON,
    used_for="Swiss PDA1 certificate coverage",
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
    short_label="ESTV estimate",
    url=ESTV_CALCULATOR_SOURCE.url,
    category="Swiss",
    last_checked=CHECKED_ON,
    used_for="Estimated Swiss tax curve for employees without override",
    is_external_calculator=True,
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

