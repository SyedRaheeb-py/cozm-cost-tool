# UK / Swiss Assignment Cost Estimator

A Django web application for estimating two-year employer assignment costs for a move from Switzerland to the United Kingdom using **2026/27** UK rules. It provides two tabs: a **Cost estimate** tab for pay, benefits, grossed-up UK tax, and deductions, and an **Immigration** tab covering visa, business visit, passport, sponsor obligations, timelines, and immigration fees.

## Requirements

* **Python 3.10+** (required for `str | None` union type annotations)
* **Django 5.2** (pinned in `requirements.txt`)

## Install and Run

```bash
git clone https://github.com/SyedRaheeb-py/cozm-cost-tool.git
cd cozm-cost-tool
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
```

Once the development server starts, open `http://127.0.0.1:8000/` in your browser. In production or shared environments, set `DJANGO_SECRET_KEY` in the environment; the application reads `DJANGO_SECRET_KEY` from the environment and uses a development-only fallback when unset.

## What's new

* **Bootstrap layout:** Structured `base.html` and `cost_estimate.html` using Bootstrap 5 grid rows/columns, cards, responsive tables, badges, input groups, and collapsible assumptions (`<details>`) so inputs, KPIs, and line-item cost tables stay clear across desktop and mobile viewports.
* **Text-fragment citations:** Added `Source.cited_url` URL-encoding helpers (`#:~:text=...` with spaces, pound signs, hyphens, and punctuation encoded) on immigration criteria, timelines, cost lines, and UK/HMRC calculation sources so links open official pages and highlight the exact supporting text.
* **Routes:** Wired named URLs in `urls.py` (`cost_estimate`, `immigration`, and `@require_POST`-protected `cost_estimate_json` at `estimate/json/`) paired with Django views that evaluate `AssignmentCostForm`, handle `GrossUpConvergenceError`, and format `Decimal` totals to `PENNY` (`ROUND_HALF_UP`).
* **Web Speech API voice (Chrome/Edge recommended):** Added `json_script` context injection in `base.html` and client-side logic in `voice.js` using `SpeechRecognition` / `webkitSpeechRecognition` (`en-GB`), `speechSynthesis`, `Intl.NumberFormat` GBP formatting, background `fetch()` to `/estimate/json/` with automatic form submission on `onend`, form `input`/`change` cache invalidation, `not-allowed` and `network` error handling, and a disabled-button fallback in browsers without speech recognition (such as Firefox); Chrome or Edge is recommended for live voice recognition.

## Tests

Run the test suite with:

```bash
python manage.py test
```

The test suite currently contains **41 tests** covering UK income tax and Personal Allowance tapering, Swiss social security and currency rounding, benefit exemption/taxability tagging, iterative gross-up convergence, form validation, views/URLs, and immigration requirements/links. It explicitly asserts the reference two-year figures, including the **£549,015.54** two-year total and the **1.78×** multiple of home pay.

## How It Works

When a user submits the cost estimate form, Django routes the request to the cost view, which validates inputs via `AssignmentCostForm`, converts and evaluates benefits and social security figures, solves the gross-up equation iteratively so income tax and tax-on-tax converge consistently, and renders the structured cost breakdown table; the immigration view passes structured guidance data, cost lines, and assumptions straight to its template. Statutory thresholds, rates, and source citations live as structured data in `estimator/rules.py` and `estimator/immigration.py` rather than being hardcoded across views or templates. See [docs/design.md](docs/design.md) for full architecture and design notes.

## Key Assumptions

* **Social security (PDA1):** The employee remains covered by the Swiss social security scheme under a PDA1 certificate for the assignment, so no UK National Insurance or Class 1A NI is charged.
* **Hypothetical Swiss tax:** Taken from the Swiss Federal Tax Administration (ESTV) calculator for the 2026 tax year (Zurich city, single, no church tax) and treated as an input rather than recalculated from scratch.
* **Relocation exemption:** The **£8,000** UK qualifying relocation exemption is shared between moving costs and temporary housing, and any unused portion of the cap carries forward into Year 2.
* **Immigration costs:** Immigration fees and timelines live on the **Immigration** tab and are kept separate from the pay, benefits, and tax cost table on the **Cost estimate** tab.

## Limitations

* Supports a single assignment direction only (Switzerland to the United Kingdom).
* Immigration figures and guidance are fixed for the reference test case rather than dynamically calculated from user inputs.
* Does not persist estimates or user data to a database.
* Does not model Scottish income tax bands or rates.

## Use of AI

I used Claude to research and verify UK and Swiss tax and immigration rules against official sources, explain Django and tax concepts while I was learning, plan the implementation steps, and review my code in words. Whenever Claude pointed out a bug or edge case, I fixed it myself.

## Video Walkthrough

https://www.loom.com/share/51bc5fa060084ea68a5151469720d99e