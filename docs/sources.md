# Sources, Assumptions, and Test Case Figures

## Sources log

| Topic | Rule (your words) | Official URL | Used in |
| :--- | :--- | :--- | :--- |
| Personal Allowance 2026/27 | Personal Allowance = £12,570 a year | https://www.gov.uk/income-tax-rates | rules.py, calculator.py |
| Personal Allowance taper | Any income over £100K: for every £2, deduct £1 from the Personal Allowance. It reaches zero at £125,140 | https://www.gov.uk/income-tax-rates | calculator.py |
| Income tax bands 2026/27 (England and Northern Ireland) | Applied to taxable income (after the allowance): basic 20% up to £37,700; higher 40% from £37,701 to £125,140; additional 45% above £125,140. Same bands as GOV.UK's total-income view (£12,571 to £50,270 at 20%, and so on) | https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027 | rules.py, calculator.py |
| Employer Class 1 NI (secondary), category A | Employer pays 15% on earnings above the secondary threshold of £5,000 a year | https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027 | Not charged in the test case (Swiss scheme applies); shown as "not applicable" with this link |
| Employee Class 1 NI (primary), category A | 0% up to the primary threshold of £12,570; 8% from £12,570 to the upper earnings limit of £50,270; 2% above £50,270 | https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027 | Not charged in the test case (Swiss scheme applies) |
| Class 1A NI on benefits in kind | Employer-only charge of 15% on the taxable value of non-cash benefits, reported and paid after the tax year ends | https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027 | Not charged in the test case (no Class 1, so no Class 1A) |
| Tax equalisation, HS212 (HMRC) | The employer agrees to meet the UK income tax on the employee's agreed net pay and benefits, and that grossed-up tax is reported as part of pay (box 1). The "2026" version covers 2025/26; the principle is unchanged for 2026/27 | https://www.gov.uk/government/publications/tax-equalisation-hs212-self-assessment-helpsheet/tax-equalisation-2026-hs212 | Gross-up, assumptions |
| How to gross up, PAYE72028 (HMRC) | Grossed-up amount = tax due x 100 / (100 - combined rate of tax and employee NI). This works only when one rate applies, so the tool iterates T = UKTax(I + T) instead. Rates come from the 2026/27 rates page, not from the manual's examples | https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye72028 | Gross-up loop |
| Which social security scheme applies (UK-Switzerland) | You pay into one country's scheme at a time. A worker employed in Switzerland by an employer that normally operates there, and sent to work temporarily in the UK for up to 2 years, stays in the Swiss scheme with a certificate of coverage (PDA1), applied for in Switzerland. The certificate is evidence that no UK NI is due | https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland | Social security choice, shown in the output with this rule |
| No UK Class 1 NI for an inbound worker covered by a social security agreement (NIM33670) | An employee covered by another country's scheme under a social security agreement is not subject to UK social security law, so owes no Class 1 NI from the first day of UK work | https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim33670 | Section 3: no UK NI line |
| No Class 1A for posted workers (NIM16455) | When no Class 1 NI is payable, Class 1A on benefits is not due either; the employee gives the UK employer the home-country certificate as proof | https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim16455 | Section 3: no Class 1A on benefits |
| London housing: living accommodation benefit | Rent the employer pays directly to the landlord is a taxable benefit in kind. For rented property the value is the greater of the annual value or the rent paid, so £36,000 a year. No exemption fits | https://www.gov.uk/expenses-and-benefits-accommodation/work-out-the-value | Section 2 tag: taxable benefit in kind; part of I |
| Relocation exemption limit | Qualifying relocation costs are exempt up to £8,000 per move, for an existing employee changing workplace within the organisation, if paid by the end of the following tax year | https://www.gov.uk/expenses-and-benefits-relocation/whats-exempt | Section 2: moving costs and temporary housing |
| Relocation costs above the limit, and cash payments | Qualifying costs above £8,000 that the employer pays to suppliers are a taxable benefit (P11D). Non-qualifying amounts paid to the employee count as earnings through payroll | https://www.gov.uk/expenses-and-benefits-relocation/what-to-report-and-pay | Section 2: £2,000 excess; relocation cash allowance |
| Transporting belongings qualifies (EIM03111) | Physically moving belongings from the old home to the new, including packing and insurance in transit, is a qualifying cost | https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03111 | Section 2: moving costs (shipping) |
| Employee's travel qualifies (EIM03113) | Travel from the old home to the new home, and temporary living accommodation, are qualifying travel and subsistence costs | https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03113 | Section 2: moving costs (flights) |
| Temporary living accommodation (EIM03117) | Qualifies only while the employee intends to move on to permanent accommodation; valued at the employer's cost and counted against the £8,000 limit | https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03117 | Section 2: temporary housing |
| Flat-rate relocation allowances (EIM03139) | A round-sum cash allowance counts as qualifying only if HMRC is satisfied it is actually spent on qualifying costs; otherwise it is taxable earnings | https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03139 | Section 2 tag: relocation allowance is taxable cash |
| Swiss social security, employee share 2026 | Employee pays 5.3% for AHV/IV/EO (4.35% + 0.7% + 0.25%) on all salary, and 1.1% ALV on salary up to CHF 148,200 only | https://sozialversicherungen.admin.ch/de/d/6877/download | Section 4: hypothetical Swiss social security |
| Swiss social security overview (BSV) | The employer deducts the employee's half of AHV/IV/EO from pay and pays it with its own half | https://www.bsv.admin.ch/de/beitraege-im-ueberblick | Section 4 decision 10 |
| Hypothetical Swiss income tax, Zurich city, single, no church tax | ESTV calculator, tax year 2026, gross income CHF 170,000: federal 6,735 + cantonal 10,130 + communal 12,689 + personal tax 24 = CHF 29,578 | https://swisstaxcalculator.estv.admin.ch/#/calculator/income-wealth-tax | Section 4: hypothetical Swiss tax (decision 11) |

## Assumptions

* England rates apply, because the employee lives and works in London.
* Adjusted net income equals employment income: no Gift Aid, no pension contributions.
* 2026/27 rates are used for both assignment years, as the brief says.
* The employee stays in the Swiss social security scheme under a PDA1 certificate, so no UK National Insurance or Class 1A is due. If the assignment ran past 2 years, UK NI would apply from then.
* The CHF 5,000 relocation allowance is paid as unreceipted cash, so it is taxable cash, not a qualifying relocation cost.
* The serviced apartment is temporary accommodation before moving into the London flat, so it counts against the £8,000 relocation exemption.
* Hypothetical Swiss tax is the ESTV calculator's 2026 result, using the calculator's standard deductions. Occupational pension (BVG) is left out of the hypothetical social security, as the brief says.
* Non-occupational accident insurance is outside the brief and left out.

## Test case figures

From the research, at £1 = CHF 1.10:

| Item | CHF | GBP |
| :--- | :--- | :--- |
| Home pay: salary + bonus | 170,000.00 | 154,545.45 |
| Hypothetical Swiss income tax | 29,578.00 | 26,889.09 |
| Hypothetical AHV/IV/EO (5.3% × 170,000) | 9,010.00 | 8,190.91 |
| Hypothetical ALV (1.1% × 148,200) | 1,630.20 | 1,482.00 |
| Net home pay after hypothetical deductions | 129,781.80 | 117,983.45 |
| Taxable benefits, year 1: housing 36,000 + relocation cash 4,545.45 + relocation excess 2,000 |  | 42,545.45 |
| Taxable benefits, year 2: housing |  | 36,000.00 |
| I, year 1 |  | 160,528.90 | 
| I, year 2 |  | 153,983.45 |