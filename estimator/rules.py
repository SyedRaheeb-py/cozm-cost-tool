from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import quote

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