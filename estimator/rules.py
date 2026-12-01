from dataclasses import dataclass
from decimal import Decimal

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

PERSONAL_ALLOWANCE_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    url="https://www.gov.uk/income-tax-rates",
)
TAPER_SOURCE = Source(
    label="GOV.UK: Income Tax rates and Personal Allowance",
    url="https://www.gov.uk/income-tax-rates",
)
INCOME_TAX_BANDS_SOURCE = Source(
    label="GOV.UK: Employer rates and thresholds 2026 to 2027",
    url="https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027",
)
PAYE72028_SOURCE = Source(
    label="HMRC PAYE72028",
    url="https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye72028",
)
HS212_SOURCE = Source(
    label="HMRC HS212: Tax equalisation",
    url="https://www.gov.uk/government/publications/tax-equalisation-hs212-self-assessment-helpsheet/tax-equalisation-2026-hs212",
)
SWISS_SOCIAL_SECURITY_RATES_SOURCE = Source(
    label="Swiss social security contributions (AHV/IV/EO/ALV)",
    url="https://sozialversicherungen.admin.ch/de/d/6877/download",
)
SWISS_ALV_SOURCE = Source(
    label="Swiss social security contributions (AHV/IV/EO/ALV)",
    url="https://sozialversicherungen.admin.ch/de/d/6877/download",
)
ESTV_CALCULATOR_SOURCE = Source(
    label="ESTV Swiss tax calculator",
    url="https://swisstaxcalculator.estv.admin.ch/",
)
RELOCATION_EXEMPTION_SOURCE = Source(
    label="GOV.UK: relocation, what's exempt",
    url="https://www.gov.uk/expenses-and-benefits-relocation/whats-exempt",
)
LIVING_ACCOMMODATION_SOURCE = Source(
    label="GOV.UK: living accommodation valuation",
    url="https://www.gov.uk/expenses-and-benefits-accommodation/work-out-the-value",
)
RELOCATION_REPORTING_SOURCE = Source(
    label="GOV.UK: relocation, what to report and pay",
    url="https://www.gov.uk/expenses-and-benefits-relocation/what-to-report-and-pay",
)
UK_EMPLOYER_NIC_SOURCE = Source(
    label="GOV.UK: Employer rates and thresholds 2026 to 2027",
    url="https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027",
)
NIM33670_SOURCE = Source(
    label="HMRC NIM33670",
    url="https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim33670",
)
NIM16455_SOURCE = Source(
    label="HMRC NIM16455",
    url="https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim16455",
)
UK_CLASS_1A_NIC_SOURCE = Source(
    label="GOV.UK: CWG5 Class 1A National Insurance",
    url="https://www.gov.uk/government/publications/cwg5-class-1a-national-insurance-contributions-on-benefits-in-kind/2026-class-1a-national-insurance-contributions-on-benefits-in-kind-termination-payments-and-sporting-testimonial-payments",
)
PDA1_SWITZERLAND_SOURCE = Source(
    label="GOV.UK: PDA1 / working in the UK from Switzerland or EEA",
    url="https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland",
)