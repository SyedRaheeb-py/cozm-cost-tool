from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class TaxBand:
    """
    A dataclass in python gives a clean, lightweight container for a tax band with named attributes.
    Setting frozen=True makes each band created in the dataclass immutable once created.
    """
    name: str
    upper_taxable_income: Decimal | None
    rate: Decimal

TAX_YEAR = "2026/27"
PERSONAL_ALLOWANCE = Decimal("12570")
PERSONAL_ALLOWANCE_URL = "https://www.gov.uk/income-tax-rates"

TAPER_THRESHOLD = Decimal("100000")
TAPER_RATE_PER_POUND = Decimal("0.5")
TAPER_URL = "https://www.gov.uk/income-tax-rates"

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
INCOME_TAX_BANDS_URL = (
    "https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027"
)