from datetime import date
from django.test import SimpleTestCase, TestCase
from decimal import Decimal, ROUND_HALF_UP

from django.core.management import call_command
from django.urls import reverse

from .calculator import calculate_uk_income_tax, calculate_personal_allowance, chf_to_gbp, calculate_swiss_social_security, evaluate_benefits, BenefitItem, GrossUpConvergenceError, calculate_uk_tax_gross_up, PENNY, build_cost_table_result
from .forms import AssignmentCostForm, cleaned_data_to_calculator_inputs
from .immigration import IMMIGRATION_COST_LINES, IMMIGRATION_COST_TOTAL_GBP, IMMIGRATION_ROUTES
from .rules import Source, estimate_swiss_tax, swiss_tax_for, SWISS_TAX_POINTS
from .models import Department, Employee, Family, Seniority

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
        tax_gross_up, rounds = calculate_uk_tax_gross_up(Decimal("0"))
        self.assertEqual(tax_gross_up, Decimal("0"))
        self.assertEqual(rounds, 0)

    def test_year_1_gross_up_matches_expected_tax_and_rounds(self):
        year_1_i = Decimal("160528.90")
        tax_t, rounds = calculate_uk_tax_gross_up(year_1_i)
        recomputed_tax = calculate_uk_income_tax(year_1_i + tax_t)

        self.assertEqual(rounds, 21)
        self.assertEqual(tax_t.quantize(PENNY, rounding=ROUND_HALF_UP), Decimal("106256.37"))
        self.assertLess(abs(tax_t - recomputed_tax), Decimal("0.01"))

    def test_year_2_gross_up_matches_expected_tax_and_rounds(self):
        year_2_i = Decimal("153983.45")
        tax_t, rounds = calculate_uk_tax_gross_up(year_2_i)
        recomputed_tax = calculate_uk_income_tax(year_2_i + tax_t)

        self.assertEqual(rounds, 21)
        self.assertEqual(tax_t.quantize(PENNY, rounding=ROUND_HALF_UP), Decimal("100901.00"))
        self.assertLess(abs(tax_t - recomputed_tax), Decimal("0.01"))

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

class ViewAndUrlTests(SimpleTestCase):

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
        response = self.client.get(reverse("estimator:cost_estimate"))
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

class CostEstimateJsonTests(SimpleTestCase):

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