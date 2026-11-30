from django.test import SimpleTestCase
from decimal import Decimal, ROUND_HALF_UP
from .calculator import calculate_uk_income_tax, calculate_personal_allowance, chf_to_gbp, calculate_swiss_social_security, evaluate_benefits, BenefitItem, GrossUpConvergenceError, calculate_uk_tax_gross_up, PENNY, build_cost_table_result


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