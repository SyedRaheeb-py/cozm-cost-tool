# Assignment Cost Tool: System Design

## Overview

The application is a single-app Django project (`estimator`) with **no database** and **no REST API**. It runs locally, accepting user inputs through a standard server-rendered HTML form, running pure-Python tax and social security calculations, and rendering a structured cost breakdown.

## System Architecture Diagram

*Interactive source: [View Architecture Diagram on Excalidraw](https://excalidraw.com/#json=YKtrE7hkWm47ehx6lynU5,ysvAv0GMOAjhcXzFiVNWBg)*

![System Architecture Diagram](system_design.png)

## Request Flow

On an initial GET request, the view renders the prefilled form without running any calculations, while subsequent POST submissions follow the 7-part stateless request/response cycle below:

1. **Browser** submits (`POST`) the assignment parameters via the HTML form.
2. **`urls.py`** routes the request URL (`/` or `/immigration/`) to the matching view function.
3. **`views.py`** acts as the controller, passing request data to the form and orchestrating the response.
4. **`forms.py`** validates and cleans user inputs. If validation fails, the view re-renders the page with inline error messages.
5. **`calculator.py`** executes pure-Python tax, social security, benefit tagging, and iterative gross-up math using validated inputs.
6. **`rules.py`** supplies statutory tax rates, thresholds, allowances, and official GOV.UK / Swiss source URLs to the calculator.
7. **Templates (`estimator/templates/estimator/`)** receive the structured result object from `views.py` and render the final HTML page.

## Target File Layout

| File | Responsibility |
| :--- | :--- |
| `estimator/rules.py` | Stores statutory tax rates, NI thresholds, allowances, and official source URLs as pure data constants (no Django imports). |
| `estimator/calculator.py` | Contains pure-Python calculation logic: UK Income Tax, iterative gross-up loop, Swiss deductions, benefit tagging, and yearly totals (no Django imports). |
| `estimator/immigration.py` | Holds the five static immigration answers alongside their official source links. |
| `estimator/forms.py` | Defines form fields, country dropdown choices, prefilled defaults, and input validation rules. |
| `estimator/views.py` | Reads and validates form submissions, invokes the calculator, and renders the appropriate HTML template. |
| `estimator/urls.py` | Maps application routes (`/` and `/immigration/`) to their respective views. |
| `estimator/templates/estimator/` | Contains the shared base template and HTML pages for the cost calculator and immigration tabs. |
| `estimator/tests.py` | Houses unit tests for the pure-Python calculator and validation tests for the form. |
| `docs/design.md` | Documents the system architecture, file structure, and key design decisions. |
| `docs/system_design.png` | The system design architecture diagram |
| `docs/sources.md` | Records official tax/social security source URLs, modelling assumptions, and test-case figures. |

> **Design Note:** Keeping `rules.py` and `calculator.py` completely free of Django imports isolates business logic from web framework concerns, making unit testing straightforward and fast.

## Architectural & Design Decisions

| # | Decision | Choice | Reasoning |
| :--- | :--- | :--- | :--- |
| **1** | **How the two tabs work** | **(a)** Two URLs (`/` and `/immigration/`) sharing one base template with links styled as tabs | Keeps the stack purely Django with zero JavaScript to maintain or debug, while giving each view its own clean, bookmarkable URL. |
| **2** | **Where tax rules live** | **(a)** Constants in `rules.py`, each paired with its source URL | Makes rates and thresholds easy to read, audit against official sources, and unit-test without database migrations. |
| **3** | **Number type for money** | **(a)** Python `Decimal` | Eliminates floating-point rounding errors in penny-level tax and gross-up calculations. |
| **4** | **Shape of calculator results** | **(a)** Nested `@dataclass` hierarchy (`Result` → `Section` → `Row`) | Provides IDE autocomplete, clear named fields, and the template can loop over sections and rows |
| **5** | **Who tags each benefit** | **(a)** Automated by the tool using HMRC rules and source links | Benefit taxability is governed by statutory rules rather than user preference, ensuring consistent and verifiable classification. |
| **6** | **Form defaults** | **(a)** Prefilled with the benchmark test case | Lets users and reviewers generate a complete calculation in one click without guessing inputs. |
| **7** | **Country dropdowns** | **(a)** Switzerland (home) and UK (host) only | Matches the current specification scope while keeping `rules.py` structured for future country expansion. |
| **8** | **Gross-up loop stopping condition** | **(a)** Stop when change is under `£0.01`, with a safety cap (e.g., 100 rounds) | Stop when T changes by less than £0.01, since money is shown in pennies (about 20 rounds for the test case). It settles because the marginal rate is under 100%. The 100-round cap guarantees it stops even if a bad rate or rounding causes a loop; hitting the cap raises an error instead of showing a wrong number |
| **9** | **Applicable social security scheme** | **(a)** Swiss scheme continues under a PDA1 certificate (no UK Class 1 or Class 1A NI) | Under the UK–Switzerland agreement, an employee posted temporarily for up to 2 years by a Swiss employer remains in the Swiss scheme. |
| **10** | **Showing real Swiss social security during assignment** | **(b)** Show real Swiss employee contributions passed on under the PDA1 as a cost line in Section 3 (cancelling the hypothetical deduction) | Accurately reflects the net employer cost under a PDA1 certificate without requiring extra employer-share rate research *(employer share can be added later if time permits)*. |
| **11** | **Source of hypothetical Swiss income tax** | **(a)** Prefilled form input using the official ESTV calculator figure (labelled and linked) | Avoids hardcoding complex federal, cantonal, and communal tariff tables while keeping the input transparent and editable. If you change salary or bonus, re-run the ESTV calculator and enter its new figure. *(can be automated later if time permits)*. |

## Out of Scope

* User authentication and accounts
* Persistent database storage (the app stores no data; the SQLite file Django creates on migrate is ignored by git.)
* REST API endpoints (all interactions use server-rendered HTML views)
* Cloud deployment (the application is designed to run locally via `manage.py runserver`)