from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from .rules import Source, PENNY, CHECKED_ON
from .models import Family

@dataclass(frozen=True)
class Criterion:
    text: str
    met: str
    source: Source

@dataclass(frozen=True)
class TimelineStep:
    title: str
    detail: str
    source: Source | None = None

@dataclass(frozen=True)
class ImmigrationRoute:
    name: str
    status: str
    summary: str
    reason_not_eligible: str = ""
    criteria: tuple[Criterion, ...] = ()
    timeline: tuple[TimelineStep, ...] = ()
    recommended: bool = False

@dataclass(frozen=True)
class ImmigrationCostLine:
    item: str
    who_pays: str
    amount_gbp: Decimal
    source: tuple[Source, ...]

SSW_OVERVIEW_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker visa",
    url="https://www.gov.uk/senior-specialist-worker-visa",
    highlight="be an existing employee of an organisation",
    highlight_end="approved by the Home Office as a sponsor",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Sponsor eligibility overview",
    short_label="GOV.UK SSW visa",
)
SSW_APPLY_WINDOW_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker visa",
    url="https://www.gov.uk/senior-specialist-worker-visa",
    highlight="You can apply for a visa up to 3 months",
    highlight_end="start work in the UK",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Earliest application window",
    short_label="GOV.UK SSW visa",
)
SSW_DECISION_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker visa",
    url="https://www.gov.uk/senior-specialist-worker-visa",
    highlight="3 weeks, if you",
    highlight_end="outside the UK",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Expected visa decision time",
    short_label="GOV.UK SSW visa",
)
SSW_LENGTH_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker visa",
    url="https://www.gov.uk/senior-specialist-worker-visa",
    highlight="the time given on your certificate of sponsorship",
    highlight_end="plus 14 days",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Maximum stay length",
    short_label="GOV.UK SSW visa",
)
SSW_ELIGIBILITY_COS_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker eligibility",
    url="https://www.gov.uk/senior-specialist-worker-visa/eligibility",
    highlight="You must apply for your visa within 3 months of getting your certificate of sponsorship",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Certificate of Sponsorship application window",
    short_label="GOV.UK SSW eligibility",
)
SSW_ELIGIBILITY_OCCUPATION_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker eligibility",
    url="https://www.gov.uk/senior-specialist-worker-visa/eligibility",
    highlight="do a job that",
    highlight_end="list of eligible occupations",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Eligible occupation requirement",
    short_label="GOV.UK SSW eligibility",
)
SSW_ELIGIBILITY_SALARY_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker eligibility",
    url="https://www.gov.uk/senior-specialist-worker-visa/eligibility",
    highlight="You must be paid at least £52,500",
    highlight_end="whichever is higher",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Minimum salary threshold",
    short_label="GOV.UK SSW eligibility",
)
SSW_ELIGIBILITY_TENURE_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker eligibility",
    url="https://www.gov.uk/senior-specialist-worker-visa/eligibility",
    highlight="earning £73,900 a year or more",
    highlight_end="there is no minimum time requirement",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="High-earner tenure exemption",
    short_label="GOV.UK SSW eligibility",
)
SSW_DOCS_PASSPORT_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker documents",
    url="https://www.gov.uk/senior-specialist-worker-visa/documents-you-need-to-apply",
    highlight="a valid passport or other document that shows your identity and nationality",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Identity and nationality document requirement",
    short_label="GOV.UK SSW docs",
)
SSW_COST_VISA_FEE_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker costs",
    url="https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs",
    highlight="up to 3 years - £819",
    highlight_end="per person",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Main applicant visa fee",
    short_label="GOV.UK SSW costs",
)
SSW_COST_IHS_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker costs",
    url="https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs",
    highlight="pay the healthcare surcharge",
    highlight_end="£1,035 per year",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Immigration Health Surcharge rate",
    short_label="GOV.UK SSW costs",
)
IMMIGRATION_HEALTH_SURCHARGE_SOURCE = Source(
    label="Legislation.gov.uk: Immigration (Health Charge) Order 2015",
    url="https://www.legislation.gov.uk/uksi/2015/792/note/data.htm",
    highlight="Where the maximum period of",
    highlight_end="is more than 6 months",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Health surcharge duration rules",
    short_label="Legislation.gov.uk IHS",
)
SPONSOR_LICENCE_APPLICATION_SOURCE = Source(
    label="GOV.UK: Sponsor licence application",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/apply-for-your-licence",
    highlight="Most applications are dealt with in less than 8 weeks",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Sponsor licence processing time",
    short_label="GOV.UK sponsor licence",
)
COS_SOURCE = Source(
    label="GOV.UK: Certificates of sponsorship",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/certificates-of-sponsorship",
    highlight="Worker (except workers on the International Sportsperson visa)",
    highlight_end="£525",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Certificate of Sponsorship fee",
    short_label="GOV.UK CoS",
)
ISC_RATE_SOURCE = Source(
    label="GOV.UK: Immigration Skills Charge",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/immigration-skills-charge",
    highlight="First 12 months",
    highlight_end="£1,320",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Immigration Skills Charge rate",
    short_label="GOV.UK ISC",
)
ISC_EXEMPTION_SOURCE = Source(
    label="GOV.UK: Immigration Skills Charge",
    url="https://www.gov.uk/uk-visa-sponsorship-employers/immigration-skills-charge",
    highlight="If you’re sponsoring someone on the Global Business Mobility Senior",
    highlight_end="hold a Latvian non-citizen’s passport",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Immigration Skills Charge exemption check",
    short_label="GOV.UK ISC",
)

SKILLED_WORKER_EMPLOYER_SOURCE = Source(
    label="GOV.UK: Skilled Worker visa",
    url="https://www.gov.uk/skilled-worker-visa",
    highlight="To qualify for a Skilled Worker visa, you must:",
    highlight_end="approved by the Home Office",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Approved UK employer requirement",
    short_label="GOV.UK Skilled Worker",
)
SKILLED_WORKER_OFFER_SOURCE = Source(
    label="GOV.UK: Skilled Worker visa",
    url="https://www.gov.uk/skilled-worker-visa",
    highlight="You must have a confirmed job offer before you apply for your visa",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Confirmed job offer requirement",
    short_label="GOV.UK Skilled Worker",
)
SKILLED_WORKER_SALARY_SOURCE = Source(
    label="GOV.UK: Skilled Worker salary",
    url="https://www.gov.uk/skilled-worker-visa/your-job",
    highlight="The minimum salary for the type of work",
    highlight_end="£41,700 per year",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Skilled Worker minimum salary comparison",
    short_label="GOV.UK SW salary",
)
SKILLED_WORKER_ENGLISH_SOURCE = Source(
    label="GOV.UK: Skilled Worker visa",
    url="https://www.gov.uk/skilled-worker-visa",
    highlight="You must be able to speak, read, write and understand English.",
    highlight_end="prove your knowledge of English when you apply.",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="English language requirement",
    short_label="GOV.UK Skilled Worker",
)

EXPANSION_WORKER_TRADING_SOURCE = Source(
    label="GOV.UK: UK Expansion Worker visa",
    url="https://www.gov.uk/uk-expansion-worker-visa",
    highlight="A UK Expansion Worker visa",
    highlight_end="trading in the UK yet",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="UK trading status check",
    short_label="GOV.UK Expansion Worker",
)
EXPANSION_WORKER_ALTERNATIVE_SOURCE = Source(
    label="GOV.UK: UK Expansion Worker visa",
    url="https://www.gov.uk/uk-expansion-worker-visa",
    highlight="If your business is already trading in the UK",
    highlight_end="visa instead",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Alternative route when trading in UK",
    short_label="GOV.UK Expansion Worker",
)

GRADUATE_TRAINEE_PROGRAMME_SOURCE = Source(
    label="GOV.UK: Graduate Trainee visa",
    url="https://www.gov.uk/graduate-trainee-visa",
    highlight="Your job must be eligible",
    highlight_end="managerial or specialist role",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Graduate Trainee eligibility check",
    short_label="GOV.UK Graduate Trainee",
)

VISITING_EU_EEA_SWISS_ETA_SOURCE = Source(
    label="GOV.UK: Visiting as an EU, EEA or Swiss citizen",
    url="https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen",
    highlight="Citizens of other EU",
    highlight_end="instead of a visa",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Short-visit ETA eligibility",
    short_label="GOV.UK EU/EEA/Swiss visits",
)
VISITING_EU_EEA_SWISS_PASSPORT_SOURCE = Source(
    label="GOV.UK: Visiting as an EU, EEA or Swiss citizen",
    url="https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen",
    highlight="This must be valid for the whole time you are in the UK",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Visitor passport validity",
    short_label="GOV.UK EU/EEA/Swiss visits",
)
ETA_SOURCE = Source(
    label="GOV.UK: Electronic travel authorisation (ETA)",
    url="https://www.gov.uk/eta",
    highlight="An ETA costs £20.",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="ETA cost reference",
    short_label="GOV.UK ETA",
)
STANDARD_VISITOR_DURATION_SOURCE = Source(
    label="GOV.UK: Standard Visitor business",
    url="https://www.gov.uk/standard-visitor/visit-on-business",
    highlight="You can visit the UK as a Standard Visitor for up to 6 months",
    highlight_end="",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Standard Visitor duration limit",
    short_label="GOV.UK Standard Visitor",
)
STANDARD_VISITOR_WORK_LIMIT_SOURCE = Source(
    label="GOV.UK: Standard Visitor business",
    url="https://www.gov.uk/standard-visitor/visit-on-business",
    highlight="apply for a work visa",
    highlight_end="unpaid work in the UK",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Standard Visitor work restrictions",
    short_label="GOV.UK Standard Visitor",
)

IMMIGRATION_ROUTES: tuple[ImmigrationRoute, ...] = (
    ImmigrationRoute(
        name="Senior or Specialist Worker visa",
        status="eligible",
        summary="Global Business Mobility route for transferring an existing employee to the employer's UK branch.",
        criteria=(
            Criterion(
                text="Existing employee of a Home Office-approved sponsor",
                met="true",
                source=SSW_OVERVIEW_SOURCE,
            ),
            Criterion(
                text="Valid Certificate of Sponsorship; apply within 3 months of getting it",
                met="true",
                source=SSW_ELIGIBILITY_COS_SOURCE,
            ),
            Criterion(
                text="Job on the list of eligible occupations (assumed; occupation code required)",
                met="unknown",
                source=SSW_ELIGIBILITY_OCCUPATION_SOURCE,
            ),
            Criterion(
                text="Paid at least £52,500 or the going rate, whichever is higher",
                met="true",
                source=SSW_ELIGIBILITY_SALARY_SOURCE,
            ),
            Criterion(
                text="12 months' service abroad unless earning £73,900+ (base salary ~£136,000)",
                met="true",
                source=SSW_ELIGIBILITY_TENURE_SOURCE,
            ),
            Criterion(
                text="Valid passport or identity document for the stay",
                met="true",
                source=SSW_DOCS_PASSPORT_SOURCE,
            ),
            Criterion(
                text="Sponsor duties & ISC: UK employer holds sponsor licence; Skills Charge applies (£1,320/yr; EU exemption does not apply to Swiss nationals/employers)",
                met="true",
                source=ISC_EXEMPTION_SOURCE,
            ),
        ),
        timeline=(
            TimelineStep(
                title="Sponsor licence (if needed)",
                detail="Most decided in under 8 weeks; £750 priority for 10 working days (apply well before the start date if not already held).",
                source=SPONSOR_LICENCE_APPLICATION_SOURCE,
            ),
            TimelineStep(
                title="Sponsor assigns the CoS",
                detail="Before applying (up to 3 months before the start date) · £525 CoS fee.",
                source=COS_SOURCE,
            ),
            TimelineStep(
                title="Employee applies online",
                detail="up to 3 months before start date and within 3 months of CoS.",
                source=SSW_APPLY_WINDOW_SOURCE,
            ),
            TimelineStep(
                title="Decision",
                detail="About 3 weeks before the start date from outside the UK (plus any identity check time).",
                source=SSW_DECISION_SOURCE,
            ),
            TimelineStep(
                title="Start work in London",
                detail="On the start date · Visa granted for CoS period plus 14 days.",
                source=SSW_LENGTH_SOURCE,
            ),
        ),
        recommended=True,
    ),
    ImmigrationRoute(
        name="Skilled Worker visa",
        status="possible",
        summary="Requires a UK job offer directly from a UK-employed sponsor and an English language check rather than an intra-company transfer.",
        criteria=(
            Criterion(
                text="Work for a UK-approved sponsor employer",
                met="false",
                source=SKILLED_WORKER_EMPLOYER_SOURCE,
            ),
            Criterion(
                text="Confirmed UK job offer before applying",
                met="false",
                source=SKILLED_WORKER_OFFER_SOURCE,
            ),
            Criterion(
                text="Salary at least £41,700 per year or the job's going rate",
                met="true",
                source=SKILLED_WORKER_SALARY_SOURCE,
            ),
            Criterion(
                text="Prove knowledge of English",
                met="unknown",
                source=SKILLED_WORKER_ENGLISH_SOURCE,
            ),
        ),
        recommended=False,
    ),
    ImmigrationRoute(
        name="UK Expansion Worker visa",
        status="not eligible",
        summary="For overseas businesses setting up a first UK presence.",
        reason_not_eligible="The UK branch is already trading; Senior or Specialist Worker applies instead.",
        criteria=(
            Criterion(
                text="UK branch has not started trading yet",
                met="false",
                source=EXPANSION_WORKER_TRADING_SOURCE,
            ),
            Criterion(
                text="Use Senior or Specialist Worker when branch already trades",
                met="info",
                source=EXPANSION_WORKER_ALTERNATIVE_SOURCE,
            ),
        ),
        recommended=False,
    ),
    ImmigrationRoute(
        name="Graduate Trainee visa",
        status="not eligible",
        summary="Restricted to graduate training programmes for managerial or specialist roles.",
        reason_not_eligible="The employee is an experienced existing employee rather than on a graduate training programme.",
        criteria=(
            Criterion(
                text="Part of a graduate training programme for a managerial or specialist role",
                met="false",
                source=GRADUATE_TRAINEE_PROGRAMME_SOURCE,
            ),
        ),
        recommended=False,
    ),
    ImmigrationRoute(
        name="Business visit (ETA)",
        status="short trips only",
        summary="Short business visits up to 6 months with a £20 ETA; no paid or unpaid UK work.",
        criteria=(
            Criterion(
                text="Swiss citizens can use an ETA instead of a visa for short trips",
                met="true",
                source=VISITING_EU_EEA_SWISS_ETA_SOURCE,
            ),
            Criterion(
                text="ETA costs £20",
                met="info",
                source=ETA_SOURCE,
            ),
            Criterion(
                text="Standard Visitor business activities up to 6 months",
                met="true",
                source=STANDARD_VISITOR_DURATION_SOURCE,
            ),
            Criterion(
                text="Work visa required for any other paid or unpaid work in the UK",
                met="info",
                source=STANDARD_VISITOR_WORK_LIMIT_SOURCE,
            ),
            Criterion(
                text="Passport valid for the whole time in the UK",
                met="true",
                source=VISITING_EU_EEA_SWISS_PASSPORT_SOURCE,
            ),
        ),
        recommended=False,
    ) 
)

IMMIGRATION_COST_LINES: tuple[ImmigrationCostLine, ...] = (
    ImmigrationCostLine(
        item="Visa fee (up to 3 yrs, outside UK)",
        who_pays="Employer (assumed)",
        amount_gbp=Decimal("819.00"),
        source=(SSW_COST_VISA_FEE_SOURCE,),
    ),
    ImmigrationCostLine(
        item="Health surcharge (2 yrs + 14d; usually £1,035/yr)",
        who_pays="Employer (assumed)",
        amount_gbp=Decimal("2587.50"),
        source=(SSW_COST_IHS_SOURCE, IMMIGRATION_HEALTH_SURCHARGE_SOURCE),
    ),
    ImmigrationCostLine(
        item="CoS",
        who_pays="Employer (must)",
        amount_gbp=Decimal("525.00"),
        source=(COS_SOURCE,),
    ),
    ImmigrationCostLine(
        item="Skills Charge (£1,320 × 2 yrs)",
        who_pays="Employer (must)",
        amount_gbp=Decimal("2640.00"),
        source=(ISC_RATE_SOURCE,),  
    ),
    ImmigrationCostLine(
        item="ETA",
        who_pays="Employer (assumed)",
        amount_gbp=Decimal("20.00"),
        source=(ETA_SOURCE,),
    ),
)

IMMIGRATION_COST_TOTAL_GBP: Decimal = sum(
    (line.amount_gbp for line in IMMIGRATION_COST_LINES),
    Decimal("0.00"),
)

IMMIGRATION_ASSUMPTIONS: tuple[str, ...] = (
    "Assumes a medium or large sponsor that already holds a sponsor licence, so the Certificate of Sponsorship can be assigned straight away; the 21-day lead time does not include waiting for an identity-check appointment.",
    "Assumes the employer pays every immigration cost listed above and includes the extra 14 days added to the CoS duration on the healthcare surcharge (£2,070.00 for 2 full years plus £517.50 half-year charge for the remaining 14 days).",
    "If no sponsor licence is held yet, a medium or large Worker licence adds £1,682 and typically takes under 8 weeks (or £750 for 10-working-day priority), so start the licence process well ahead of the target start date.",
    "Immigration Skills Charge exemption conclusion: does not apply because Switzerland is not in the EU and the transfer is from a Swiss employer rather than an EU business operating in the EU, so the full £1,320/year charge applies.",
    "Secondment Worker and Service Supplier visas are not applicable because this is an intra-group transfer to the employer's own UK branch rather than a contract for a UK client.",
    "All children are assumed to be under 18 when they apply, as the employee model does not store ages.",
    "Dependants are assumed to apply from outside the UK together with the main applicant (2 years + 14 days).",
    "Assumes the employer pays dependants' visa and health surcharge costs as a policy choice.",
)

DEPENDANT_VISA_SOURCE = Source(
    label="GOV.UK: Senior or Specialist Worker - partner and children",
    url="https://www.gov.uk/senior-specialist-worker-visa/your-partner-and-children",
    highlight="Each family member will need",
    highlight_end="pay the visa fee",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Dependant visa fee",
    short_label="GOV.UK dependants",
)
PARTNER_IHS_SOURCE = Source(
    label="GOV.UK: Pay for UK healthcare as part of your immigration application",
    url="https://www.gov.uk/healthcare-immigration-application/how-much-pay",
    highlight="£1,035 per year for all other visa and immigration applications",
    highlight_end="for a 3-year visa",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Partner health surcharge rate",
    short_label="GOV.UK IHS rates",
)
CHILD_IHS_SOURCE = Source(
    label="GOV.UK: Pay for UK healthcare as part of your immigration application",
    url="https://www.gov.uk/healthcare-immigration-application/how-much-pay",
    highlight="£776 per year for visa",
    highlight_end="at time of application",
    category="Immigration",
    last_checked=CHECKED_ON,
    used_for="Child health surcharge rate",
    short_label="GOV.UK IHS rates",
)

DEPENDANT_VISA_FEE_GBP = Decimal("819.00")

PARTNER_IHS_2YR_GBP = Decimal("1035.00") * Decimal("2")
PARTNER_IHS_HALF_YEAR_GBP = Decimal("517.50")
PARTNER_COST_GBP: Decimal = (
    DEPENDANT_VISA_FEE_GBP + PARTNER_IHS_2YR_GBP + PARTNER_IHS_HALF_YEAR_GBP
)

CHILD_IHS_2YR_GBP = Decimal("776.00") * Decimal("2")
CHILD_IHS_HALF_YEAR_GBP = Decimal("388.00")
CHILD_COST_GBP: Decimal = (
    DEPENDANT_VISA_FEE_GBP + CHILD_IHS_2YR_GBP + CHILD_IHS_HALF_YEAR_GBP
)

def immigration_cost_for_employee(employee) -> Decimal:
    total = IMMIGRATION_COST_TOTAL_GBP
    if employee.family in (Family.PARTNER, Family.PARTNER_CHILDREN):
        total += PARTNER_COST_GBP
    if employee.family == Family.PARTNER_CHILDREN:
        total += CHILD_COST_GBP * Decimal(employee.children)

    return total

# From SSW_DECISION_SOURCE: about 3 weeks for a decision from outside the UK.
VISA_LEAD_TIME_DAYS = 21

def immigration_breakdown(employee) -> tuple[ImmigrationCostLine, ...]:
    lines: list[ImmigrationCostLine] = list(IMMIGRATION_COST_LINES)

    if employee.family in (Family.PARTNER, Family.PARTNER_CHILDREN):
        lines.append(
            ImmigrationCostLine(
                item="Partner: visa fee and health surcharge",
                who_pays="Employer (assumed)",
                amount_gbp=PARTNER_COST_GBP,
                source=(
                    DEPENDANT_VISA_SOURCE,
                    PARTNER_IHS_SOURCE,
                    IMMIGRATION_HEALTH_SURCHARGE_SOURCE,
                ),
            )
        )

    if employee.family == Family.PARTNER_CHILDREN and employee.children > 0:
        children_count = int(employee.children)
        total_children_gbp = (CHILD_COST_GBP * Decimal(children_count)).quantize(
            PENNY, rounding=ROUND_HALF_UP
        )
        lines.append(
            ImmigrationCostLine(
                item=f"Children: {children_count} × £{CHILD_COST_GBP:,.2f}",
                who_pays="Employer (assumed)",
                amount_gbp=total_children_gbp,
                source=(
                    DEPENDANT_VISA_SOURCE,
                    CHILD_IHS_SOURCE,
                    IMMIGRATION_HEALTH_SURCHARGE_SOURCE,
                ),
            )
        )

    return tuple(lines)