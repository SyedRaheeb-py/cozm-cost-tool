import json
from datetime import date, timedelta
from django.test import SimpleTestCase, TestCase
from decimal import Decimal, ROUND_HALF_UP

from django.core.management import call_command
from django.urls import reverse

from .calculator import calculate_uk_income_tax, calculate_personal_allowance, chf_to_gbp, calculate_swiss_social_security, evaluate_benefits, BenefitItem, GrossUpConvergenceError, calculate_uk_tax_gross_up, PENNY, build_cost_table_result
from .forms import AssignmentCostForm, cleaned_data_to_calculator_inputs, GroupCriteriaForm, MatchForm
from .immigration import IMMIGRATION_COST_LINES, IMMIGRATION_COST_TOTAL_GBP, IMMIGRATION_ROUTES, immigration_cost_for_employee, immigration_breakdown
from .rules import Source, estimate_swiss_tax, swiss_tax_for
from .models import Department, Employee, Family, Seniority
from .group import Assumptions, all_estimates, employee_to_calculator_inputs, estimate_group, PersonEstimate
from .selection import SelectionCriteria, check_eligibility, earliest_start, evaluate_team, suggest_team, cost_per_fit, Eligibility, Selection, rank_matches
from .presenters import TeamRow, build_team_rows, sort_rows, split_excluded
from .state import (
    criteria_from_form,
    current_selection,
    employee_choices,
    save_selection,
)

class UkIncomeTaxTests(SimpleTestCase):

    def test_taper_rule_salary_50k(self):
        self.assertEqual(calculate_personal_allowance(Decimal("50000")), Decimal("12570"))

    def test_taper_rule_salary_110k(self):
        self.assertEqual(calculate_personal_allowance(Decimal("110000")), Decimal("7570"))

    def test_taper_rule_salary_addition_rate(self):
        self.assertEqual(calculate_personal_allowance(Decimal("125140")), Decimal("0"))

    def test_taper_rule_salary_200k(self):
        self.assertEqual(calculate_personal_allowance(Decimal("200000")), Decimal("0"))

    def test_basic_rate_salary_30k(self):
        self.assertEqual(calculate_uk_income_tax(Decimal("30000")), Decimal("3486"))

    def test_higher_rate_salary_60k(self):
        self.assertEqual(calculate_uk_income_tax(Decimal("60000")), Decimal("11432"))

    def test_tapered_allowance_salary_110k(self):
        self.assertEqual(calculate_uk_income_tax(Decimal("110000")), Decimal("33432"))

    def test_additional_rate_zero_allowance_200k(self):
        self.assertEqual(calculate_uk_income_tax(Decimal("200000")), Decimal("76203"))

    def test_edge_case_0(self):
        self.assertEqual(calculate_uk_income_tax(Decimal("0")), Decimal("0"))
    
    def test_edge_case_no_tax_on_pa(self):
        self.assertEqual(calculate_uk_income_tax(Decimal("12570")), Decimal("0"))

    
class SwissSocialSecurityCurrencyTests(SimpleTestCase):

    def test_for_chf_salary_170k(self):
        self.assertEqual(calculate_swiss_social_security(Decimal("170000")), (Decimal("9010.00"), Decimal("1630.20")))

    def test_for_chf_salary_100k(self):
        self.assertEqual(calculate_swiss_social_security(Decimal("100000")), (Decimal("5300.00"), Decimal("1100.00")))

    def test_for_chf_to_gbp(self):
        self.assertEqual(chf_to_gbp(Decimal("5000"), Decimal("1.10")), Decimal("4545.45"))

class BenefitTaggingTests(SimpleTestCase):
    
    def setUp(self):
        self.benefits = [
            BenefitItem(
                name = "Housing allowance",
                annual_amount_gbp=Decimal("36000.00"),
                years=(1,2),
                kind="rent_to_landlord",
            ),
            BenefitItem(
                name="Relocation cash allowance",
                annual_amount_gbp=Decimal("4545.45"),
                years=(1,),
                kind="cash_to_employee",
            ),
            BenefitItem(
                name="Moving costs",
                annual_amount_gbp=Decimal("6000.00"),
                years=(1,),
                kind="qualifying_relocation",
            ),
            BenefitItem(
                name="Temporary housing",
                annual_amount_gbp=Decimal("4000"),
                years=(1,),
                kind="qualifying_relocation",
            ),
        ]

    def test_year_1_taxable_benefits_total_and_shared_relocation_exemption(self):
        tagged, remaining_cap = evaluate_benefits(self.benefits, year=1)
        total_taxable = sum((item.taxable_amount_gbp for item in tagged), Decimal("0"))
        self.assertEqual(total_taxable, Decimal("42545.45"))
        self.assertEqual(remaining_cap, Decimal("0"))

        by_name = {item.name: item for item in tagged}
        moving = by_name["Moving costs"]
        temp_housing = by_name["Temporary housing"]

        self.assertEqual(moving.cost_gbp, Decimal("6000.00"))
        self.assertEqual(moving.exempt_amount_gbp, Decimal("6000.00"))
        self.assertEqual(moving.taxable_amount_gbp, Decimal("0"))
        self.assertEqual(moving.tag, "not taxable in the UK")

        self.assertEqual(temp_housing.cost_gbp, Decimal("4000.00"))
        self.assertEqual(temp_housing.exempt_amount_gbp, Decimal("2000.00"))
        self.assertEqual(temp_housing.taxable_amount_gbp, Decimal("2000.00"))
        self.assertEqual(temp_housing.tag, "taxable benefit in kind")


    def test_year_2_taxable_benefits_total_and_carryover_exemption(self):
        _, remaining_cap_after_y1 = evaluate_benefits(self.benefits, year=1)
        tagged_y2, remaining_cap_after_y2 = evaluate_benefits(
            self.benefits,
            year=2,
            remaining_relocation_exemption=remaining_cap_after_y1,
        )
        total_taxable_y2 = sum((item.taxable_amount_gbp for item in tagged_y2), Decimal("0"))
        self.assertEqual(total_taxable_y2, Decimal("36000.00"))
        self.assertEqual(remaining_cap_after_y2, Decimal("0"))

    def test_moving_costs_within_exemption_are_not_taxable(self):
        moving_only = [
            BenefitItem(
                name="Qualifying moving costs",
                annual_amount_gbp=Decimal("6000.00"),
                years=(1,),
                kind="qualifying_relocation",
            )
        ]
        tagged, remaining_cap = evaluate_benefits(moving_only, year=1)
        self.assertEqual(len(tagged), 1)
        self.assertEqual(tagged[0].tag, "not taxable in the UK")
        self.assertEqual(tagged[0].cost_gbp, Decimal("6000.00"))
        self.assertEqual(tagged[0].exempt_amount_gbp, Decimal("6000.00"))
        self.assertEqual(tagged[0].taxable_amount_gbp, Decimal("0"))
        self.assertEqual(remaining_cap, Decimal("2000.00"))


class GrossUpTests(SimpleTestCase):
    
    def test_zero_income_gives_zero_gross_up(self):
        result = calculate_uk_tax_gross_up(Decimal("0"))
        self.assertEqual(result.tax_gbp, Decimal("0"))
        self.assertEqual(result.rounds, 0)

    def test_year_1_gross_up_matches_expected_tax_and_rounds(self):
        year_1_i = Decimal("160528.90")
        result = calculate_uk_tax_gross_up(year_1_i)
        recomputed_tax = calculate_uk_income_tax(year_1_i + result.tax_gbp)

        self.assertEqual(result.rounds, 21)
        self.assertEqual(
            result.tax_gbp.quantize(PENNY, rounding=ROUND_HALF_UP),
            Decimal("106256.37"),
        )
        self.assertLess(abs(result.tax_gbp - recomputed_tax), Decimal("0.01"))

    def test_year_2_gross_up_matches_expected_tax_and_rounds(self):
        year_2_i = Decimal("153983.45")
        result = calculate_uk_tax_gross_up(year_2_i)
        recomputed_tax = calculate_uk_income_tax(year_2_i + result.tax_gbp)

        self.assertEqual(result.rounds, 21)
        self.assertEqual(
            result.tax_gbp.quantize(PENNY, rounding=ROUND_HALF_UP),
            Decimal("100901.00"),
        )
        self.assertLess(abs(result.tax_gbp - recomputed_tax), Decimal("0.01"))

    def test_tiny_round_cap_raise_convergence_error(self):
        with self.assertRaises(GrossUpConvergenceError):
            calculate_uk_tax_gross_up(Decimal("150000"), max_rounds=2) 

class CostTableResultTests(SimpleTestCase):

    def setUp(self):
        self.benefits = [
            BenefitItem(
                name="Housing allowance",
                annual_amount_gbp=Decimal("36000.00"),
                years=(1, 2),
                kind="rent_to_landlord",
            ),
            BenefitItem(
                name="Relocation cash allowance",
                annual_amount_gbp=Decimal("4545.45"),
                years=(1,),
                kind="cash_to_employee",
            ),
            BenefitItem(
                name="Moving costs",
                annual_amount_gbp=Decimal("6000.00"),
                years=(1,),
                kind="qualifying_relocation",
            ),
            BenefitItem(
                name="Temporary housing",
                annual_amount_gbp=Decimal("4000.00"),
                years=(1,),
                kind="qualifying_relocation",
            ),
        ]

    def test_sections_and_totals_for_standard_case(self):
        result = build_cost_table_result(
            salary_chf=Decimal("150000"),
            bonus_chf=Decimal("20000"),
            chf_per_gbp=Decimal("1.10"),
            hypothetical_swiss_tax_chf=Decimal("29578"),
            benefits=self.benefits,
        )

        sec1, sec2, sec3, sec4 = result.sections

        sec1_y1 = sum((r.year_1_gbp for r in sec1.rows), Decimal("0"))
        sec1_y2 = sum((r.year_2_gbp for r in sec1.rows), Decimal("0"))
        self.assertEqual(sec1_y1, Decimal("154545.45"))
        self.assertEqual(sec1_y2, Decimal("154545.45"))

        sec2_y1 = sum((r.year_1_gbp for r in sec2.rows), Decimal("0"))
        sec2_y2 = sum((r.year_2_gbp for r in sec2.rows), Decimal("0"))
        self.assertEqual(sec2_y1, Decimal("50545.45"))
        self.assertEqual(sec2_y2, Decimal("36000.00"))

        sec3_y1 = sum((r.year_1_gbp for r in sec3.rows), Decimal("0"))
        sec3_y2 = sum((r.year_2_gbp for r in sec3.rows), Decimal("0"))
        sec4_y1 = sum((r.year_1_gbp for r in sec4.rows), Decimal("0"))
        sec4_y2 = sum((r.year_2_gbp for r in sec4.rows), Decimal("0"))

        self.assertEqual(result.year_1_total_gbp, sec1_y1 + sec2_y1 + sec3_y1 + sec4_y1)
        self.assertEqual(result.year_2_total_gbp, sec1_y2 + sec2_y2 + sec3_y2 + sec4_y2)
        self.assertEqual(result.year_1_total_gbp.quantize(PENNY, rounding=ROUND_HALF_UP),Decimal("284458.18"))
        self.assertEqual(result.year_2_total_gbp.quantize(PENNY, rounding=ROUND_HALF_UP),Decimal("264557.36"))
        self.assertEqual(result.two_year_total_gbp.quantize(PENNY, rounding=ROUND_HALF_UP),Decimal("549015.54"))
        self.assertEqual(result.multiple_of_home_pay, Decimal("1.78"))

class AssignmentCostFormTests(SimpleTestCase):

    def valid_payload(self)-> dict[str, str]:
        return {
            "home_country": "CH",
            "host_country": "GB",
            "annual_salary_chf": "150000",
            "annual_bonus_chf": "20000",
            "exchange_rate_chf_per_gbp": "1.10",
            "hypothetical_swiss_tax_chf": "29578",
            "london_housing_monthly_gbp": "3000",
            "relocation_allowance_chf": "5000",
            "moving_costs_gbp": "6000",
            "temporary_housing_gbp": "4000",
        }

    def test_case_values_are_valid_and_cleaned_data_holds_decimals(self):
        form = AssignmentCostForm(data=self.valid_payload())
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsInstance(form.cleaned_data["annual_salary_chf"], Decimal)
        self.assertIsInstance(form.cleaned_data["annual_bonus_chf"], Decimal)
        self.assertIsInstance(form.cleaned_data["exchange_rate_chf_per_gbp"], Decimal)
        self.assertIsInstance(form.cleaned_data["hypothetical_swiss_tax_chf"], Decimal)
        self.assertIsInstance(form.cleaned_data["london_housing_monthly_gbp"], Decimal)
        self.assertIsInstance(form.cleaned_data["relocation_allowance_chf"], Decimal)
        self.assertIsInstance(form.cleaned_data["moving_costs_gbp"], Decimal)
        self.assertIsInstance(form.cleaned_data["temporary_housing_gbp"], Decimal)

    def test_missing_salary_is_invalid_with_custom_message(self):
        payload = self.valid_payload()
        payload["annual_salary_chf"] = ""
        form = AssignmentCostForm(data=payload)
        self.assertFalse(form.is_valid())
        self.assertIn("Enter the annual salary in CHF.", form.errors["annual_salary_chf"])

    def test_negative_bonus_is_invalid(self):
        payload = self.valid_payload()
        payload["annual_bonus_chf"] = "-100"
        form = AssignmentCostForm(data=payload)
        self.assertFalse(form.is_valid())
        self.assertIn("annual_bonus_chf", form.errors)

    def test_zero_exchange_rate_is_invalid(self):
        payload = self.valid_payload()
        payload["exchange_rate_chf_per_gbp"] = "0"
        form = AssignmentCostForm(data=payload)
        self.assertFalse(form.is_valid())
        self.assertIn("exchange_rate_chf_per_gbp", form.errors)

    def test_unsupported_country_pair_raises_non_field_error(self):
        payload = self.valid_payload()
        payload["home_country"] = "GB"
        payload["host_country"] = "CH"
        form = AssignmentCostForm(data=payload)
        self.assertFalse(form.is_valid())
        self.assertIn(
            "Only Switzerland to United Kingdom assignments are supported in this version.",
            form.non_field_errors(),
        )

    def test_forty_digit_input_is_rejected(self):
        payload = self.valid_payload()
        payload["annual_salary_chf"] = "1" * 40
        form = AssignmentCostForm(data=payload)
        self.assertFalse(form.is_valid())
        self.assertIn("annual_salary_chf", form.errors)

    def test_conversion_function_produces_expected_benefits_and_inputs(self):
        form = AssignmentCostForm(data=self.valid_payload())
        self.assertTrue(form.is_valid(), form.errors)

        inputs = cleaned_data_to_calculator_inputs(form.cleaned_data)
        benefits_by_name = {item.name: item for item in inputs["benefits"]}

        self.assertEqual(
            benefits_by_name["Housing allowance"].annual_amount_gbp,
            Decimal("36000.00"),
        )
        self.assertEqual(
            benefits_by_name["Relocation cash allowance"].annual_amount_gbp,
            Decimal("4545.45"),
        )
        self.assertEqual(inputs["salary_chf"], Decimal("150000.00"))
        self.assertEqual(inputs["bonus_chf"], Decimal("20000.00"))
        self.assertEqual(inputs["chf_per_gbp"], Decimal("1.1000"))
        self.assertEqual(inputs["hypothetical_swiss_tax_chf"], Decimal("29578.00"))

class ViewAndUrlTests(TestCase):

    def post_payload(self) -> dict[str, str]:
        return {
            "home_country": "CH",
            "host_country": "GB",
            "annual_salary_chf": "150000",
            "annual_bonus_chf": "20000",
            "exchange_rate_chf_per_gbp": "1.10",
            "hypothetical_swiss_tax_chf": "29578",
            "london_housing_monthly_gbp": "3000",
            "relocation_allowance_chf": "5000",
            "moving_costs_gbp": "6000",
            "temporary_housing_gbp": "4000",
        }

    def test_get_cost_estimate_returns_200_with_button_and_initial_salary(self):
        response = self.client.get(f"{reverse('estimator:cost_estimate')}?mode=individual")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Calculate")
        self.assertContains(response, "150000.00")

    def test_post_test_case_values_returns_200_with_two_year_total(self):
        response = self.client.post(
            reverse("estimator:cost_estimate"),
            data=self.post_payload(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "549,015.54")

    def test_post_empty_salary_returns_200_with_custom_error(self):
        payload = self.post_payload()
        payload["annual_salary_chf"] = ""
        response = self.client.post(
            reverse("estimator:cost_estimate"),
            data=payload,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter the annual salary in CHF.")

    def test_post_test_case_values_shows_multiple_and_relocation_note(self):
        response = self.client.post(
            reverse("estimator:cost_estimate"),
            data=self.post_payload(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "549,015.54")
        self.assertContains(response, "1.78")
        self.assertContains(response, "Year 1 (£)", count=1)
        self.assertContains(response, "exempt")
        self.assertContains(response, "taxable")

class ImmigrationTabTests(SimpleTestCase):

    def test_get_immigration_returns_200_and_all_route_names(self):
        self.assertEqual(IMMIGRATION_COST_TOTAL_GBP, Decimal("6591.50"))
        response = self.client.get(reverse("estimator:immigration"))
        self.assertEqual(response.status_code, 200)
        for route in IMMIGRATION_ROUTES:
            self.assertContains(response, route.name)
        self.assertContains(response, "passport")
        self.assertContains(response, "ETA")
        self.assertContains(response, "6,591.50")

    def test_exactly_one_recommended_route_and_all_criteria_cited(self):
        recommended_count = sum(1 for route in IMMIGRATION_ROUTES if route.recommended)
        self.assertEqual(recommended_count, 1)

        total_criteria = 0
        total_timeline_sources = 0
        for route in IMMIGRATION_ROUTES:
            for criterion in route.criteria:
                self.assertTrue(criterion.source.highlight.strip())
                self.assertTrue(criterion.source.url.startswith("https://www.gov.uk/"))
                self.assertIn("#:~:text=", criterion.source.cited_url)
                total_criteria += 1

            for step in route.timeline:
                if step.source is not None:
                    self.assertTrue(step.source.highlight.strip())
                    self.assertTrue(step.source.url.startswith("https://www.gov.uk/"))
                    self.assertIn("#:~:text=", step.source.cited_url)
                    total_timeline_sources += 1

        self.assertGreater(total_criteria, 0)
        self.assertGreater(total_timeline_sources, 0)

        self.assertGreaterEqual(len(IMMIGRATION_COST_LINES), 1)
        
        for line in IMMIGRATION_COST_LINES:
            self.assertGreaterEqual(len(line.source), 1)
            for source in line.source:
                self.assertTrue(source.highlight.strip())
                self.assertIn("#:~:text=", source.cited_url)
                self.assertTrue(
                    source.url.startswith("https://www.gov.uk/")
                    or source.url.startswith("https://www.legislation.gov.uk/")
                )

class ScrollToTextCitationTests(SimpleTestCase):

    def test_cited_url_encodes_spaces_pound_and_punctuation(self):
        source = Source(
            label="GOV.UK: Income Tax rates and Personal Allowance",
            url="https://www.gov.uk/income-tax-rates",
            highlight="The standard Personal Allowance is £12,570",
        )
        self.assertEqual(
            source.cited_url,
            "https://www.gov.uk/income-tax-rates#:~:text="
            "The%20standard%20Personal%20Allowance%20is%20%C2%A312%2C570",
        )

    def test_cited_url_returns_plain_url_when_highlight_empty(self):
        source = Source(
            label="ESTV Swiss tax calculator",
            url="https://swisstaxcalculator.estv.admin.ch/",
            highlight="",
        )
        self.assertEqual(
            source.cited_url,
            "https://swisstaxcalculator.estv.admin.ch/",
        )

    def test_gov_uk_and_hmrc_result_sources_have_highlight_and_text_fragment(self):
        result = build_cost_table_result(
            salary_chf=Decimal("150000"),
            bonus_chf=Decimal("20000"),
            chf_per_gbp=Decimal("1.10"),
            hypothetical_swiss_tax_chf=Decimal("29578"),
            benefits=[
                BenefitItem(
                    name="Housing allowance",
                    annual_amount_gbp=Decimal("36000.00"),
                    years=(1, 2),
                    kind="rent_to_landlord",
                ),
                BenefitItem(
                    name="Relocation cash allowance",
                    annual_amount_gbp=Decimal("4545.45"),
                    years=(1,),
                    kind="cash_to_employee",
                ),
                BenefitItem(
                    name="Moving costs",
                    annual_amount_gbp=Decimal("6000.00"),
                    years=(1,),
                    kind="qualifying_relocation",
                ),
                BenefitItem(
                    name="Temporary housing",
                    annual_amount_gbp=Decimal("4000.00"),
                    years=(1,),
                    kind="qualifying_relocation",
                ),
            ],
        )

        checked_count = 0
        for section in result.sections:
            for row in section.rows:
                for source in row.sources:
                    if "gov.uk" in source.url or "hmrc.gov.uk" in source.url:
                        self.assertTrue(
                            source.highlight.strip(),
                            msg=f"Missing highlight for {source.label} ({source.url})",
                        )
                        self.assertIn("#:~:text=", source.cited_url)
                        checked_count += 1

        self.assertGreater(checked_count, 0)

    def test_cited_url_encodes_hyphens_as_percent_2d(self):
        source=Source(
            label="GOV.UK: Visa costs",
            url="https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs",
            highlight="up to 3 years - £819",
        )
        self.assertEqual(
            source.cited_url,
            "https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs"
            "#:~:text=up%20to%203%20years%20%2D%20%C2%A3819",
        )

class CostEstimateJsonTests(TestCase):

    def valid_payload(self) -> dict[str, str]:
        return {
            "home_country": "CH",
            "host_country": "GB",
            "annual_salary_chf": "150000",
            "annual_bonus_chf": "20000",
            "exchange_rate_chf_per_gbp": "1.10",
            "hypothetical_swiss_tax_chf": "29578",
            "london_housing_monthly_gbp": "3000",
            "relocation_allowance_chf": "5000",
            "moving_costs_gbp": "6000",
            "temporary_housing_gbp": "4000",
        }

    def test_post_valid_case_returns_200_with_exact_two_year_total(self):
        response = self.client.post(
            reverse("estimator:cost_estimate_json"),
            data=self.valid_payload(),
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["two_year_total_gbp"], "549015.54")
        self.assertEqual(payload["multiple_of_home_pay"], "1.78")

    def test_post_empty_salary_returns_400_with_custom_message(self):
        payload = self.valid_payload()
        payload["annual_salary_chf"] = ""
        response = self.client.post(
            reverse("estimator:cost_estimate_json"),
            data=payload,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Enter the annual salary in CHF.", response.content.decode())

    def test_get_returns_405_method_not_allowed(self):
        response = self.client.get(reverse("estimator:cost_estimate_json"))
        self.assertEqual(response.status_code, 405)

class SwissTaxTests(SimpleTestCase):
    def test_exact_anchor_points(self):
        self.assertEqual(
            estimate_swiss_tax(170000, Family.SINGLE),
            Decimal("29578.00")
        )
        self.assertEqual(
            estimate_swiss_tax(170000, Family.PARTNER),
            Decimal("22478.00"),
        )

    def test_family_ordering_at_same_gross(self):
        gross = Decimal("170000")
        t_children = estimate_swiss_tax(gross, Family.PARTNER_CHILDREN)
        t_partner = estimate_swiss_tax(gross, Family.PARTNER)
        t_single = estimate_swiss_tax(gross, Family.SINGLE)
        self.assertLess(t_children, t_partner)
        self.assertLess(t_partner, t_single)

    def test_interpolated_single_150k_between_brackets(self):
        tax_150k = estimate_swiss_tax(150000, Family.SINGLE)
        self.assertGreater(tax_150k, Decimal("18647"))
        self.assertLess(tax_150k, Decimal("29578"))

    def test_swiss_tax_for_uses_override_when_present(self):
        emp = Employee(
            employee_id="E999",
            first_name="Anna",
            last_name="Meier",
            department=Department.ENGINEERING,
            seniority=Seniority.SENIOR,
            family=Family.SINGLE,
            role="Backend Engineer",
            salary_chf=Decimal("170000.00"),
            bonus_chf=Decimal("0.00"),
            children=0,
            skills="Python;Django",
            fit_score=80,
            available_from=date(2027, 1, 4),
            notice_weeks=8,
            swiss_tax_override_chf=Decimal("31250.50"),
        )
        amount, source_label = swiss_tax_for(emp)
        self.assertEqual(source_label, "provided")
        self.assertEqual(amount, Decimal("31250.50"))

    def test_swiss_tax_for_without_override_returns_estimate(self):
        emp = Employee(
            employee_id="E998",
            first_name="Lukas",
            last_name="Weber",
            department=Department.ENGINEERING,
            seniority=Seniority.MID,
            family=Family.PARTNER,
            role="Backend Engineer",
            salary_chf=Decimal("150000.00"),
            bonus_chf=Decimal("20000.00"),
            children=0,
            skills="Python;PostgreSQL",
            fit_score=75,
            available_from=date(2027, 1, 4),
            notice_weeks=8,
            swiss_tax_override_chf=None,
        )
        amount, source_label = swiss_tax_for(emp)
        self.assertEqual(source_label, "estimate")
        self.assertEqual(amount, estimate_swiss_tax(Decimal("170000.00"), Family.PARTNER))

    def test_dependants_property(self):
        base = dict(
            employee_id="E997",
            first_name="Elena",
            last_name="Rossi",
            department=Department.DATA,
            seniority=Seniority.MID,
            role="Data Analyst",
            salary_chf=Decimal("120000.00"),
            bonus_chf=Decimal("10000.00"),
            skills="SQL;Python",
            fit_score=70,
            available_from=date(2027, 1, 4),
            notice_weeks=4,
        )
        single = Employee(family=Family.SINGLE, children=0, **base)
        partner = Employee(family=Family.PARTNER, children=0, **base)
        family_2 = Employee(family=Family.PARTNER_CHILDREN, children=2, **base)

        self.assertEqual(single.dependants, 0)
        self.assertEqual(partner.dependants, 1)
        self.assertEqual(family_2.dependants, 3)

class EmployeeDataTests(TestCase):
    def test_import_employees_is_idempotent_and_valid(self):
        call_command("import_employees")
        qs = Employee.objects.all()
        self.assertEqual(qs.count(), 200)

        ids = list(qs.values_list("employee_id", flat=True))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(emp.salary_chf > 0 for emp in qs))

        call_command("import_employees")
        self.assertEqual(Employee.objects.count(), 200)

class GroupEstimatorTests(TestCase):
    def test_group_total_equals_sum_of_individual_totals(self):
        employees = [
            Employee.objects.create(
                employee_id="E901",
                first_name="Clara",
                last_name="Vogel",
                department=Department.ENGINEERING,
                seniority=Seniority.SENIOR,
                family=Family.SINGLE,
                role="Backend Engineer",
                salary_chf=Decimal("150000.00"),
                bonus_chf=Decimal("20000.00"),
                children=0,
                skills="Python;Django",
                fit_score=80,
                available_from=date(2027,1,4),
                notice_weeks=8,
            ),
            Employee.objects.create(
                employee_id="E902",
                first_name="Marc",
                last_name="Baumann",
                department=Department.DATA,
                seniority=Seniority.MID,
                family=Family.PARTNER,
                role="Data Engineer",
                salary_chf=Decimal("130000.00"),
                bonus_chf=Decimal("10000.00"),
                children=0,
                skills="SQL;Python",
                fit_score=75,
                available_from=date(2027, 1, 4),
                notice_weeks=4,
            )
        ]
        group=estimate_group(employees, Assumptions())
        valid_people = [p for p in group.estimates if p.two_year_total_gbp is not None]
        summed_people = sum((p.two_year_total_gbp for p in valid_people), Decimal("0.00"))

        self.assertEqual(group.error_count, 0)
        self.assertEqual(group.two_year_total_gbp, summed_people)
        component_sum = sum(group.component_totals_gbp.values(), Decimal("0.00"))
        delta = Decimal("0.01") * len(group.estimates)
        self.assertAlmostEqual(
            component_sum, 
            group.two_year_total_gbp,
            delta=delta,
        )

    def test_single_person_matches_existing_calculator_and_test_case(self):
        emp = Employee(
            employee_id="E903",
            first_name="Test",
            last_name="Case",
            department=Department.ENGINEERING,
            seniority=Seniority.SENIOR,
            family=Family.PARTNER,
            role="Backend Engineer",
            salary_chf=Decimal("150000.00"),
            bonus_chf=Decimal("20000.00"),
            children=0,
            skills="Python;Django",
            fit_score=80,
            available_from=date(2027, 1, 4),
            notice_weeks=8,
            swiss_tax_override_chf=Decimal("29578.00"),
        )
        assumptions = Assumptions()

        direct_result = build_cost_table_result(
            **employee_to_calculator_inputs(emp, assumptions)
        )
        group = estimate_group([emp], assumptions)
        person = group.estimates[0]

        self.assertIsNone(person.error)
        self.assertEqual(person.swiss_tax_source, "provided")
        self.assertEqual(person.cost_result, direct_result)
        self.assertEqual(
            person.cost_result.two_year_total_gbp.quantize(PENNY, rounding=ROUND_HALF_UP),
            Decimal("549015.54"),
        )
        self.assertEqual(
            person.two_year_total_gbp,
            (person.cost_result.two_year_total_gbp + person.immigration_cost_gbp).quantize(PENNY, rounding=ROUND_HALF_UP),
        )
        self.assertEqual(
            group.year_1_total_gbp + group.year_2_total_gbp,
            group.two_year_total_gbp,
        )

    def test_all_estimates_reads_fresh_db_rows(self):
        Employee.objects.create(
            employee_id="E904",
            first_name="First",
            last_name="Row",
            department=Department.FINANCE,
            seniority=Seniority.JUNIOR,
            family=Family.SINGLE,
            role="Financial Analyst",
            salary_chf=Decimal("100000.00"),
            bonus_chf=Decimal("5000.00"),
            children=0,
            skills="Excel;SQL",
            fit_score=65,
            available_from=date(2027, 1, 4),
            notice_weeks=4,
        )
        self.assertEqual(len(all_estimates().estimates), 1)

        Employee.objects.create(
            employee_id="E905",
            first_name="Second",
            last_name="Row",
            department=Department.PRODUCT,
            seniority=Seniority.MID,
            family=Family.PARTNER_CHILDREN,
            role="Product Manager",
            salary_chf=Decimal("135000.00"),
            bonus_chf=Decimal("12000.00"),
            children=1,
            skills="Roadmapping;SQL",
            fit_score=72,
            available_from=date(2027, 1, 4),
            notice_weeks=8,
        )
        self.assertEqual(len(all_estimates().estimates), 2)

class ImmigrationCostTests(SimpleTestCase):
    def test_single_employee_immigration_cost(self):
        emp = Employee(family=Family.SINGLE, children=0)
        self.assertEqual(immigration_cost_for_employee(emp), Decimal("6591.50"))

    def test_partner_immigration_cost(self):
        emp = Employee(family=Family.PARTNER, children=0)
        self.assertEqual(immigration_cost_for_employee(emp), Decimal("9998.00"))

    def test_partner_and_two_children_immigration_cost(self):
        emp = Employee(family=Family.PARTNER_CHILDREN, children=2)
        self.assertEqual(immigration_cost_for_employee(emp), Decimal("15516.00"))

    def test_immigration_breakdown_matches_totals(self):
        cases = [
            (Family.SINGLE, 0, Decimal("6591.50")),
            (Family.PARTNER, 0, Decimal("9998.00")),
            (Family.PARTNER_CHILDREN, 2, Decimal("15516.00")),
        ]
        for family, children, expected in cases:
            emp = Employee(family=family, children=children)
            lines = immigration_breakdown(emp)
            total = sum((line.amount_gbp for line in lines), Decimal("0.00"))
            self.assertEqual(immigration_cost_for_employee(emp), expected)
            self.assertEqual(total, expected)

def _make_estimate(
    employee_id: str,
    total_gbp: Decimal,
    fit_score: int,
    department: str = Department.ENGINEERING,
    seniority: str = Seniority.SENIOR,
    skills: str = "Python;SQL",
    available_from: date = date(2027, 1, 4),
    notice_weeks: int = 4,
    multiple: Decimal | None = None,
    error: str | None = None,
) -> PersonEstimate:
    emp = Employee(
        employee_id=employee_id,
        first_name="Test",
        last_name=employee_id,
        department=department,
        seniority=seniority,
        family=Family.SINGLE,
        role="Engineer",
        salary_chf=Decimal("150000.00"),
        bonus_chf=Decimal("20000.00"),
        children=0,
        skills=skills,
        fit_score=fit_score,
        available_from=available_from,
        notice_weeks=notice_weeks,
    )
    return PersonEstimate(
        employee=emp,
        cost_result=None,
        immigration_cost_gbp=Decimal("6591.50"),
        two_year_total_gbp=None if error else total_gbp,
        multiple_of_home_pay=multiple,
        swiss_tax_source="estimate",
        error=error,
    )


class SelectionTests(SimpleTestCase):
    TODAY = date(2027, 1, 4)
    START = date(2027, 3, 1)

    def _criteria(self, **overrides) -> SelectionCriteria:
        defaults = {
            "budget_gbp": Decimal("20000000.00"),
            "start_date": self.START,
            "today": self.TODAY,
            "headcount": 20,
        }
        defaults.update(overrides)
        return SelectionCriteria(**defaults)

    def test_department_filter_exclusion_reason(self):
        est = _make_estimate("E1", Decimal("500000.00"), 80, department=Department.FINANCE)
        criteria = self._criteria(department=Department.DATA)

        elig = check_eligibility(est, criteria)
        self.assertFalse(elig.eligible)
        self.assertEqual(elig.reason, "Not in Finance")

    def test_notice_period_and_visa_lead_time_overlap(self):
        emp_12w = Employee(available_from=self.TODAY, notice_weeks=12)
        self.assertEqual(earliest_start(emp_12w, self.TODAY), date(2027, 3, 29))

        est_12w = _make_estimate("E1", Decimal("500000.00"), 80, notice_weeks=12)
        elig_12w = check_eligibility(est_12w, self._criteria())
        self.assertFalse(elig_12w.eligible)
        self.assertIn("29 Mar 2027", elig_12w.reason)

        emp_4w = Employee(available_from=self.TODAY, notice_weeks=4)
        self.assertEqual(earliest_start(emp_4w, self.TODAY), date(2027, 2, 1))

    def test_generous_budget_picks_top_n_with_zero_swaps(self):
        pool = [
            _make_estimate("E1", Decimal("400000.00"), 70),
            _make_estimate("E2", Decimal("450000.00"), 95),
            _make_estimate("E3", Decimal("420000.00"), 85),
        ]
        criteria = self._criteria(budget_gbp=Decimal("5000000.00"), headcount=2)

        result = suggest_team(pool, criteria)
        self.assertEqual([p.employee.employee_id for p in result.team], ["E2", "E3"])
        self.assertEqual(result.swaps, 0)
        self.assertTrue(result.within_budget)

    def test_tight_budget_greedy_swap_a_and_c(self):
        a = _make_estimate("A", Decimal("300000.00"), 90)
        b = _make_estimate("B", Decimal("290000.00"), 80)
        c = _make_estimate("C", Decimal("210000.00"), 60)
        criteria = self._criteria(budget_gbp=Decimal("520000.00"), headcount=2)

        result = suggest_team([a, b, c], criteria)
        self.assertEqual([p.employee.employee_id for p in result.team], ["A", "C"])
        self.assertEqual(result.total_gbp, Decimal("510000.00"))
        self.assertTrue(result.within_budget)
        self.assertEqual(result.swaps, 1)

    def test_impossible_budget_reports_over_by_and_swaps(self):
        a = _make_estimate("A", Decimal("300000.00"), 90)
        b = _make_estimate("B", Decimal("290000.00"), 80)
        c = _make_estimate("C", Decimal("210000.00"), 60)
        criteria = self._criteria(budget_gbp=Decimal("400000.00"), headcount=2)

        result = suggest_team([a, b, c], criteria)
        self.assertEqual([p.employee.employee_id for p in result.team], ["B", "C"])
        self.assertEqual(result.total_gbp, Decimal("500000.00"))
        self.assertFalse(result.within_budget)
        self.assertEqual(result.swaps, 2)
        self.assertTrue(any("over by" in msg for msg in result.messages))

    def test_too_few_eligible_adds_only_message(self):
        pool = [
            _make_estimate("E1", Decimal("400000.00"), 80, notice_weeks=4),
            _make_estimate("E2", Decimal("400000.00"), 75, notice_weeks=12),
        ]
        criteria = self._criteria(headcount=2)

        result = suggest_team(pool, criteria)
        self.assertEqual(len(result.team), 1)
        self.assertTrue(any(msg.startswith("Only") for msg in result.messages))

    def test_calculation_error_excluded_with_reason(self):
        bad = _make_estimate("E_BAD", Decimal("400000.00"), 90, error="Gross-up did not converge")
        good = _make_estimate("E_OK", Decimal("400000.00"), 80)
        criteria = self._criteria(headcount=1)

        result = suggest_team([bad, good], criteria)
        excluded_map = {est.employee.employee_id: reason for est, reason in result.excluded}
        self.assertEqual(excluded_map["E_BAD"], "Couldn't calculate cost")
        self.assertEqual([p.employee.employee_id for p in result.team], ["E_OK"])

    def test_evaluate_team_matches_suggest_team(self):
        pool = [
            _make_estimate("A", Decimal("300000.00"), 90),
            _make_estimate("B", Decimal("290000.00"), 80),
            _make_estimate("C", Decimal("210000.00"), 60),
        ]
        criteria = self._criteria(budget_gbp=Decimal("520000.00"), headcount=2)

        suggested = suggest_team(pool, criteria)
        chosen_ids = [p.employee.employee_id for p in suggested.team]
        manual = evaluate_team(chosen_ids, pool, criteria)

        self.assertEqual(manual.total_gbp, suggested.total_gbp)
        self.assertEqual(manual.difference_gbp, suggested.difference_gbp)
        self.assertEqual(manual.within_budget, suggested.within_budget)

    def test_suggest_team_is_deterministic(self):
        pool = [
            _make_estimate("E3", Decimal("410000.00"), 85),
            _make_estimate("E1", Decimal("410000.00"), 85),
            _make_estimate("E2", Decimal("400000.00"), 85),
            _make_estimate("E4", Decimal("450000.00"), 92),
        ]
        criteria = self._criteria(headcount=2)

        r1 = suggest_team(pool, criteria)
        r2 = suggest_team(list(reversed(pool)), criteria)

        self.assertEqual(
            [p.employee.employee_id for p in r1.team],
            [p.employee.employee_id for p in r2.team],
        )

    def test_skill_filter_case_insensitive_and_seniority_filter(self):
        est = _make_estimate(
            "E1",
            Decimal("500000.00"),
            80,
            seniority=Seniority.MID,
            skills="Python;Django",
        )
        skill_criteria = self._criteria(skill="python")
        self.assertTrue(check_eligibility(est, skill_criteria).eligible)

        seniority_criteria = self._criteria(seniority=Seniority.SENIOR)
        elig = check_eligibility(est, seniority_criteria)
        self.assertFalse(elig.eligible)
        self.assertTrue(elig.reason.startswith("Not "))

    def test_selection_criteria_validation(self):
        with self.assertRaises(ValueError):
            SelectionCriteria(
                budget_gbp=Decimal("0.00"),
                start_date=self.START,
                today=self.TODAY,
            )
        with self.assertRaises(ValueError):
            SelectionCriteria(
                budget_gbp=Decimal("1000000.00"),
                start_date=date(2027, 1, 3),
                today=self.TODAY,
            )

    def test_evaluate_team_unknown_id_and_ineligible_not_on_bench(self):
        eligible_ok = _make_estimate("E_OK", Decimal("400000.00"), 85)
        eligible_bench = _make_estimate("E_BENCH", Decimal("410000.00"), 80)
        ineligible_dept = _make_estimate(
            "E_FIN",
            Decimal("420000.00"),
            90,
            department=Department.FINANCE,
        )
        criteria = self._criteria(department=Department.ENGINEERING, headcount=2)

        result = evaluate_team(
            ["E_OK", "E_FIN", "NOPE"],
            [eligible_ok, eligible_bench, ineligible_dept],
            criteria,
        )
        bench_ids = {p.employee.employee_id for p in result.bench}
        self.assertEqual(bench_ids, {"E_BENCH"})
        self.assertIn("Test E_FIN: Not in Finance", result.messages)
        self.assertTrue(any("NOPE" in msg for msg in result.messages))

    def test_zero_fit_score_has_infinite_cost_per_fit(self):
        zero_fit = _make_estimate("Z0", Decimal("290000.00"), 0)
        normal = _make_estimate("A", Decimal("300000.00"), 90)

        self.assertEqual(cost_per_fit(zero_fit), Decimal("Infinity"))
        self.assertGreater(cost_per_fit(zero_fit), cost_per_fit(normal))

    def test_rank_matches_tie_break_cap_limit_and_messages(self):
        pool = [
            _make_estimate("E1", Decimal("500000.00"), 90),
            _make_estimate("E2", Decimal("420000.00"), 90),
            _make_estimate("E3", Decimal("590000.00"), 95),
            _make_estimate("E4", Decimal("400000.00"), 88),
            _make_estimate("E5", Decimal("410000.00"), 85),
            _make_estimate("E6", Decimal("390000.00"), 80),
            _make_estimate("E7", Decimal("650000.00"), 99),
            _make_estimate("E8", Decimal("700000.00"), 98),
        ]
        criteria = self._criteria(budget_gbp=Decimal("600000.00"), headcount=5)

        result = rank_matches(pool, criteria, max_cost_gbp=Decimal("600000.00"), limit=5)
        self.assertEqual(
            [est.employee.employee_id for est, _ in result.matches],
            ["E3", "E2", "E1", "E4", "E5"],
        )
        self.assertEqual(result.over_cost_count, 2)
        self.assertIn("2 more match but cost over £600,000", result.messages)

    def test_rank_matches_no_matches_and_few_matches_messages(self):
        pool = [
            _make_estimate("E1", Decimal("400000.00"), 90, department=Department.ENGINEERING),
            _make_estimate("E2", Decimal("410000.00"), 85, department=Department.ENGINEERING),
            _make_estimate("E3", Decimal("420000.00"), 80, department=Department.ENGINEERING),
        ]

        no_match_criteria = self._criteria(department=Department.FINANCE, headcount=5)
        no_match_result = rank_matches(
            pool,
            no_match_criteria,
            max_cost_gbp=Decimal("600000.00"),
            limit=5,
        )
        self.assertEqual(no_match_result.matches, ())
        self.assertIn("No one matches these requirements", no_match_result.messages)

        few_match_criteria = self._criteria(department=Department.ENGINEERING, headcount=5)
        few_match_result = rank_matches(
            pool,
            few_match_criteria,
            max_cost_gbp=Decimal("600000.00"),
            limit=5,
        )
        self.assertEqual(len(few_match_result.matches), 3)
        self.assertIn("Only 3 people match", few_match_result.messages)

class RealDataSelectionTests(TestCase):
    def test_imported_200_employees_selection(self):
        call_command("import_employees")
        group = all_estimates()
        self.assertEqual(len(group.estimates), 200)

        criteria = SelectionCriteria(
            budget_gbp=Decimal("20000000.00"),
            start_date=date(2027, 4, 1),
            today=date(2027, 1, 4),
            headcount=20,
        )
        result = suggest_team(group.estimates, criteria)
        self.assertEqual(len(result.team), 20)
        self.assertTrue(result.within_budget)

    def test_imported_200_employees_tight_budget(self):
            call_command("import_employees")
            group = all_estimates()
            criteria = SelectionCriteria(
                budget_gbp=Decimal("9000000.00"),
                start_date=date(2027, 4, 1),
                today=date(2027, 1, 4),
                headcount=20,
            )
            result = suggest_team(group.estimates, criteria)
            self.assertEqual(len(result.team), 20)
            self.assertTrue(result.within_budget)
            self.assertEqual(result.swaps, 68)
            self.assertEqual(result.total_gbp, Decimal("8998584.71"))
            self.assertEqual(result.messages, ())

class FilterFormTests(SimpleTestCase):
    TODAY = date(2027, 1, 4)

    def test_group_and_match_forms_valid_and_reject_invalid(self):
        valid_start = (self.TODAY + timedelta(weeks=12)).isoformat()
        self.assertTrue(
            GroupCriteriaForm(
                {"start_date": valid_start, "budget_gbp": "10000000", "headcount": "20"},
                today=self.TODAY,
            ).is_valid()
        )
        self.assertTrue(
            MatchForm(
                {"start_date": valid_start, "max_cost_gbp": "600000"},
                today=self.TODAY,
            ).is_valid()
        )

        bad_group = GroupCriteriaForm(
            {"start_date": "2027-01-03", "budget_gbp": "0", "headcount": "20"},
            today=self.TODAY,
        )
        self.assertFalse(bad_group.is_valid())
        self.assertIn("start_date", bad_group.errors)
        self.assertIn("budget_gbp", bad_group.errors)

        bad_match = MatchForm(
            {"start_date": valid_start, "max_cost_gbp": "0"},
            today=self.TODAY,
        )
        self.assertFalse(bad_match.is_valid())
        self.assertIn("max_cost_gbp", bad_match.errors)

    def test_criteria_from_form_normalizes_empty_filters(self):
        criteria = criteria_from_form(
            {
                "start_date": date(2027, 4, 1),
                "department": "",
                "seniority": "  ",
                "skill": " Python ",
            },
            today=self.TODAY,
            budget=Decimal("600000.00"),
            headcount=5,
        )
        self.assertIsNone(criteria.department)
        self.assertIsNone(criteria.seniority)
        self.assertEqual(criteria.skill, "Python")

class StateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_employees")

    def test_session_round_trip_empty_and_employee_choices(self):
        self.assertIsNone(current_selection({}))
        self.assertEqual(len(employee_choices()), 200)

        criteria = SelectionCriteria(
            budget_gbp=Decimal("10000000.00"),
            start_date=date(2027, 4, 1),
            today=date(2027, 1, 4),
            headcount=10,
        )

        suggested_session = {}
        save_selection(suggested_session, criteria, mode="suggested")
        json.dumps(suggested_session["team"])
        rebuilt_suggested = current_selection(suggested_session, today=date(2027, 1, 4))
        suggested_ids = [p.employee.employee_id for p in rebuilt_suggested.selection.team]
        self.assertEqual(len(suggested_ids), 10)

        manual_ids = list(reversed(suggested_ids[:5]))
        manual_session = {}
        save_selection(manual_session, criteria, mode="manual", chosen_ids=manual_ids)
        json.dumps(manual_session["team"])
        rebuilt_manual = current_selection(manual_session, today=date(2027, 1, 4))
        self.assertEqual(
            [p.employee.employee_id for p in rebuilt_manual.selection.team],
            manual_ids,
        )

    def test_expired_start_date_clears_session_and_returns_none(self):
        criteria = SelectionCriteria(
            budget_gbp=Decimal("10000000.00"),
            start_date=date(2027, 4, 1),
            today=date(2027, 1, 4),
            headcount=10,
        )
        session = {}
        save_selection(session, criteria, mode="suggested")

        result = current_selection(session, today=date(2027, 4, 2))
        self.assertIsNone(result)
        self.assertNotIn("team", session)

    def test_broken_session_clears_and_returns_none(self):
        session = {"team": {"mode": "suggested"}}
        result = current_selection(session, today=date(2027, 1, 4))
        self.assertIsNone(result)
        self.assertNotIn("team", session)

class PresenterTests(SimpleTestCase):
    def test_rows_order_sorting_fallback_and_split_excluded(self):
        elig = Eligibility(eligible=True, reason="", earliest_start=date(2027, 2, 1))
        team_row = TeamRow(_make_estimate("T1", Decimal("600000.00"), 70), True, elig)
        bench_row = TeamRow(_make_estimate("B1", Decimal("200000.00"), 99), False, elig)

        criteria = SelectionCriteria(
            budget_gbp=Decimal("1000000.00"),
            start_date=date(2027, 4, 1),
            today=date(2027, 1, 4),
            headcount=1,
        )
        selection = Selection(
            team=(team_row.estimate,),
            bench=(bench_row.estimate,),
            excluded=(),
            total_gbp=Decimal("600000.00"),
            budget_gbp=Decimal("1000000.00"),
            difference_gbp=Decimal("400000.00"),
            average_cost_gbp=Decimal("600000.00"),
            average_fit=Decimal("70.0"),
            within_budget=True,
            swaps=0,
            messages=(),
        )
        built = build_team_rows(selection, criteria)
        self.assertEqual([r.on_team for r in built], [True, False])

        fallback, used_fallback = sort_rows([bench_row, team_row], "bogus")
        self.assertEqual(used_fallback, "default")
        self.assertEqual([r.estimate.employee.employee_id for r in fallback], ["T1", "B1"])

        cost_desc, used_cost = sort_rows([bench_row, team_row], "-cost")
        self.assertEqual(used_cost, "-cost")
        self.assertEqual([r.estimate.employee.employee_id for r in cost_desc], ["T1", "B1"])

        excluded = [
            (_make_estimate("E1", Decimal("400000.00"), 80), "Not in Engineering"),
            (_make_estimate("E2", Decimal("400000.00"), 80), "No Python skill"),
            (_make_estimate("E3", Decimal("400000.00"), 80), "Missing salary data"),
        ]
        others, counts = split_excluded(excluded)
        self.assertEqual([e.employee.employee_id for e, _ in others], ["E3"])
        self.assertEqual(sorted(counts), [("No Python skill", 1), ("Not in Engineering", 1)])

    def test_sort_multiple_descending_uses_multiple_not_fit(self):
        elig = Eligibility(eligible=True, reason="", earliest_start=date(2027, 2, 1))
        low_multiple_high_fit = TeamRow(
            _make_estimate("E1", Decimal("500000.00"), 95, multiple=Decimal("1.50")),
            True,
            elig,
        )
        high_multiple_low_fit = TeamRow(
            _make_estimate("E2", Decimal("500000.00"), 70, multiple=Decimal("2.10")),
            True,
            elig,
        )

        ordered, used = sort_rows([low_multiple_high_fit, high_multiple_low_fit], "-multiple")
        self.assertEqual(used, "-multiple")
        self.assertEqual(
            [r.estimate.employee.employee_id for r in ordered],
            ["E2", "E1"],
        )