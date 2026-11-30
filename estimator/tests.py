from django.test import SimpleTestCase
from decimal import Decimal
from .calculator import calculate_uk_income_tax, calculate_personal_allowance, chf_to_gbp, calculate_swiss_social_security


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