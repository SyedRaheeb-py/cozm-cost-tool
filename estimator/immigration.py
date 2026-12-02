from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class ImmigrationSource:
    label: str
    url: str

@dataclass(frozen=True)
class ImmigrationAnswer:
    heading: str
    body: str
    sources: tuple[ImmigrationSource, ...]

@dataclass(frozen=True)
class ImmigrationCostLine:
    item: str
    who_pays: str
    amount_gbp: Decimal
    source: ImmigrationSource

SENIOR_WORKER_OVERVIEW_SOURCE = ImmigrationSource(
    label="GOV.UK: Senior or Specialist Worker visa, Overview",
    url="https://www.gov.uk/senior-specialist-worker-visa"
)
SENIOR_WORKER_ELIGIBILITY_SOURCE = ImmigrationSource(
    label="GOV.UK: Senior or Specialist Worker visa, Eligibility",
    url="https://www.gov.uk/senior-specialist-worker-visa/eligibility",
)
SENIOR_WORKER_COSTS_SOURCE = ImmigrationSource(
    label="GOV.UK: Senior or Specialist Worker visa, How much it costs",
    url="https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs",
)
SENIOR_WORKER_DOCS_SOURCE = ImmigrationSource(
    label="GOV.UK: Senior or Specialist Worker visa, Documents you'll need",
    url="https://www.gov.uk/senior-specialist-worker-visa/documents-you-need-to-apply",
)
IMMIGRATION_HEALTH_SURCHARGE_SOURCE = ImmigrationSource(
    label="GOV.UK: Pay for UK healthcare as part of your immigration application, How much you have to pay",
    url="https://www.gov.uk/healthcare-immigration-application/how-much-pay",
)
VISITING_EU_EEA_SWISS_SOURCE = ImmigrationSource(
    label="GOV.UK: Visiting the UK as an EU, EEA or Swiss citizen",
    url="https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen",
)
ETA_SOURCE = ImmigrationSource(
    label="GOV.UK: Get an electronic travel authorisation (ETA)",
    url="https://www.gov.uk/eta",
)
STANDARD_VISITOR_BUSINESS_SOURCE = ImmigrationSource(
    label="GOV.UK: Standard Visitor, Visiting on business",
    url="https://www.gov.uk/standard-visitor/visit-on-business",
)
SPONSORSHIP_EMPLOYERS_SOURCE = ImmigrationSource(
    label="GOV.UK: UK visa sponsorship for employers",
    url="https://www.gov.uk/uk-visa-sponsorship-employers",
)
SPONSOR_LICENCE_APPLICATION_SOURCE = ImmigrationSource(
    label="GOV.UK: UK visa sponsorship for employers, Apply for your licence",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/apply-for-your-licence",
)
COS_SOURCE = ImmigrationSource(
    label="GOV.UK: UK visa sponsorship for employers, Certificates of sponsorship",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/certificates-of-sponsorship",
)
ISC_SOURCE = ImmigrationSource(
    label="GOV.UK: UK visa sponsorship for employers, Immigration skills charge",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/immigration-skills-charge",
)
SPONSOR_DUTIES_SOURCE = ImmigrationSource(
    label="GOV.UK: UK visa sponsorship for employers, Your responsibilities",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/your-responsibilities",
)
RIGHT_TO_WORK_SOURCE = ImmigrationSource(
    label="GOV.UK: Check a job applicant's right to work",
    url="https://www.gov.uk/check-job-applicant-right-to-work",
)


IMMIGRATION_ANSWERS: tuple[ImmigrationAnswer, ...] = (
    ImmigrationAnswer(
        heading="Work permit",
        body=(
            "The employee needs a Senior or Specialist Worker visa (Global Business Mobility), "
            "which replaced the Intra-company Transfer visa for working at the employer's UK branch "
            "with a certificate of sponsorship (CoS) from a licensed sponsor. "
            "Salary must be at least £52,500 or the job's going rate (whichever is higher), and "
            "the salary here is above £73,900, so the 12-month overseas service rule does not "
            "apply (and the 3 years' service would meet it anyway)."
        ),
        sources=(
            SENIOR_WORKER_OVERVIEW_SOURCE,
            SENIOR_WORKER_ELIGIBILITY_SOURCE,
        ),
    ),
    ImmigrationAnswer(
        heading="Business visit",
        body=(
            "A Swiss citizen does not need a visa for a short business trip, but needs an "
            "electronic travel authorisation (ETA) costing £20 and can visit for up to 6 months for "
            "permitted business activities such as meetings and intra-company knowledge sharing. "
            "They cannot do paid or unpaid work for a UK company on a business visit."
        ),
        sources=(
            VISITING_EU_EEA_SWISS_SOURCE,
            ETA_SOURCE,
            STANDARD_VISITOR_BUSINESS_SOURCE,
        ),
    ),
    ImmigrationAnswer(
        heading="Passport",
        body=(
            "A Swiss national ID card is only accepted in specific cases (such as settled or "
            "pre-settled status), so this employee needs a valid passport for the entire stay. "
            "For the work visa application, they will provide a valid passport or identity/nationality "
            "document alongside their CoS reference number, job title, salary, and occupation code "
            "(with maintenance covered if the CoS confirms employer support)."
        ),
        sources=(
            VISITING_EU_EEA_SWISS_SOURCE,
            SENIOR_WORKER_DOCS_SOURCE,
        ),
    ),
    ImmigrationAnswer(
        heading="What the UK company must do",
        body=(
            "The UK employer must hold a sponsor licence and assign a CoS (£525 per worker CoS), "
            "which the worker must use to apply within 3 months. For a medium or large sponsor, the "
            "Immigration Skills Charge is £1,320 for the first 12 months plus £660 per additional "
            "6 months (£2,640 for 2 years), and the company must complete right-to-work checks, "
            "keep required records, and report changes or compliance issues."
        ),
        sources=(
            SPONSORSHIP_EMPLOYERS_SOURCE,
            SPONSOR_LICENCE_APPLICATION_SOURCE,
            COS_SOURCE,
            ISC_SOURCE,
            SPONSOR_DUTIES_SOURCE,
            RIGHT_TO_WORK_SOURCE,
        ),
    ),
    ImmigrationAnswer(
        heading="Timeline and costs",
        body=(
            "Get the ETA before any pre-move business trip, assign the CoS in early January 2026, "
            "apply from 6 January 2026 (up to 3 months before the 6 April 2026 start date and "
            "within 3 months of CoS assignment), and allow about 3 weeks for an outside-UK decision "
            "plus time for identity verification. These immigration costs are shown here on the "
            "Immigration tab rather than inside the pay, benefits, and tax cost table."
        ),
        sources=(
            SENIOR_WORKER_OVERVIEW_SOURCE,
            SENIOR_WORKER_COSTS_SOURCE,
            IMMIGRATION_HEALTH_SURCHARGE_SOURCE,
            COS_SOURCE,
            ISC_SOURCE,
            ETA_SOURCE,
        ),
    ),
)


IMMIGRATION_COST_LINES: tuple[ImmigrationCostLine, ...] = (
    ImmigrationCostLine(
        item="Visa application, up to 3 years, outside UK",
        who_pays="Employer (assumed)",
        amount_gbp=Decimal("819.00"),
        source=SENIOR_WORKER_COSTS_SOURCE,
    ),
    ImmigrationCostLine(
        item="Healthcare surcharge, 2 years plus 14-day visa period (£2,070.00 + £517.50)",
        who_pays="Employer (assumed)",
        amount_gbp=Decimal("2587.50"),
        source=IMMIGRATION_HEALTH_SURCHARGE_SOURCE,
    ),
    ImmigrationCostLine(
        item="Certificate of sponsorship",
        who_pays="Employer (must)",
        amount_gbp=Decimal("525.00"),
        source=COS_SOURCE,
    ),
    ImmigrationCostLine(
        item="Immigration Skills Charge, £1,320 × 2 years",
        who_pays="Employer (must)",
        amount_gbp=Decimal("2640.00"),
        source=ISC_SOURCE,
    ),
    ImmigrationCostLine(
        item="ETA for the business visit",
        who_pays="Employer (assumed)",
        amount_gbp=Decimal("20.00"),
        source=ETA_SOURCE,
    ),
)

IMMIGRATION_COST_TOTAL_GBP: Decimal = sum(
    (line.amount_gbp for line in IMMIGRATION_COST_LINES),
    Decimal("0.00"),
)

IMMIGRATION_ASSUMPTIONS: tuple[str, ...] = (
    "Assumes a medium or large sponsor that already holds a sponsor licence.",
    "Assumes the employer pays every immigration cost listed above and includes the extra 14 days added to the CoS duration on the healthcare surcharge (£2,070.00 for 2 full years plus £517.50 half-year charge for the remaining 14 days).",
    "If no sponsor licence is held yet, a medium or large Worker licence adds £1,682 and typically takes under 8 weeks (or £750 for 10-working-day priority), pushing licence application back to around November 2025 for a 6 April 2026 start.",
    "Immigration Skills Charge exemption conclusion: does not apply because Switzerland is not in the EU and the transfer is from a Swiss employer rather than an EU business operating in the EU, so the full £1,320/year charge applies.",
)