# UK / Swiss Assignment Cost Tool

A Django web app that estimates what it costs an employer to send employees from Switzerland to the United Kingdom for a fixed two-year assignment under tax equalisation, using **2026/27** UK rules. It works for one person or for a group: for example, choosing 20 people out of 200 for a project, within a budget and a start date. Every tax and cost figure links to the official page it comes from, with the supporting passage highlighted.

## What changed in this new update
1. **Front end:** a new layout with tabs for Cost estimate, Analytics, Immigration and Sources. There are separate Group and Individual modes, a name search dropdown, a sortable team table with alternatives collapsed, and plain-English labels and tooltips. 
**Why:** so it works like a product and makes sense to a first-time user.
2. **Citations:** every figure links to its official source and highlights the whole passage, not a fragment. Each row has a plain-English "How was this calculated?". Client-supplied figures are marked "Client input", and a Sources page lists every source with when it was last checked. 
**Why:** to make every number easy to check, and to answer Benjamin's point about highlighting whole paragraphs.
3. **Multi-person estimate:** set headcount, budget and start date, and the tool suggests a team ranked by the client's priority, fitted to the budget and checked against each person's earliest start. Compare costs side by side, swap people and see the budget change. 
**Why:** to cover "choose 20 of 200 within a budget and timeline".
4. **Analytics:** total against budget, where the money goes, how much is tax on tax, cost by department (or by role), and the five most expensive people with the reason for each. 
**Why:** a quick summary of the whole group.
5. **Voice:** ask "give me a summary", "are we within budget" and similar. An LLM only works out what was asked; all numbers come from the app, and keywords are the fallback. If no team is saved, it suggests one first. 
**Why:** it's the idea from my interview. Eval on 29 phrases: keywords 86%, LLM 95% of the 20 it answered (9 hit the free-tier rate limit).


## What it does

| Area | What you get |
|---|---|
| **Group estimate** | Set headcount, budget, target start date and optional department, seniority or skill. The tool suggests a team within budget, ranked by the client's priority score, and shows who can start in time. Compare people side by side, sort any column, swap people in or out and see the budget change. People who missed out are listed under "Other eligible people", and people who can't take part are listed with the reason. |
| **Individual estimate** | Search any employee by name or ID, or estimate someone not in the list. Each person gets a four-section cost table: home pay, assignment benefits, UK tax and employer charges (including the iterative gross-up), and Swiss deductions. It shows year 1, year 2, two-year totals and the multiple of home pay. |
| **Citations** | Each figure links to GOV.UK, HMRC manuals, legislation.gov.uk or Swiss federal sources. Each link opens the page and highlights the whole passage, using scroll-to-text fragments. A tooltip shows the quoted text, "How was this calculated?" explains every row in plain English and shows the gross-up rounds, and figures supplied by the client are marked "Client input". The **Sources** page lists every source by category, with what it's used for and when it was last checked. |
| **Analytics** | A summary of the saved team: total against budget, average cost, where the money goes (UK tax, benefits, immigration and so on), how much of the UK tax is tax on tax, cost by department (or by role when the team is from one department), and the five most expensive people with the reason for each. |
| **Immigration** | The recommended visa route, eligibility checks, timeline, and employer and employee costs, including dependants and the Immigration Health Surcharge, each with its source. |
| **Voice** | Press the microphone and ask, for example: "give me a summary", "are we within budget", "who is the most expensive", "what's the year one cost" or "show analytics". If no team is saved yet, voice runs Suggest team first and then answers. |

## Setup

You need **Python 3.10 or newer**.

```bash
git clone https://github.com/SyedRaheeb-py/cozm-cost-tool.git
cd cozm-cost-tool
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py import_employees
python manage.py runserver
```

Open http://127.0.0.1:8000/.

`import_employees` loads the 200 mock employees from `estimator/data/employees.csv`. To make a fresh set, run `python manage.py generate_employees` first.

### Optional: LLM voice

Voice works without any setup, using keyword matching. To let users ask in their own words, copy `.env.example` to `.env` and fill in:

```
GROQ_API_KEY=your-key
GROQ_MODEL=openai/gpt-oss-20b
```

If the key is missing, or the call fails or times out, voice falls back to keywords automatically. **Privacy:** only the spoken text is sent to Groq, never names, salaries or other employee data. The LLM only chooses which question was asked. Every number in an answer is calculated by the app, not the LLM.

For production, also set `DJANGO_SECRET_KEY`.

Voice recognition needs **Chrome or Edge**. In other browsers the microphone button is disabled.

## Tests and evals

```bash
python manage.py test
python manage.py eval_voice
```

- `test` runs 79 tests covering UK tax and Personal Allowance tapering, Swiss social security, the relocation exemption, the gross-up, team selection, views and immigration. They assert the brief's reference case: a two-year total of **£549,015.54** and a multiple of **1.78×** home pay.
- `eval_voice` runs 29 phrases through both voice methods and prints their accuracy. The latest run: keywords **25/29** (86%), LLM **19 of the 20 phrases it answered**, and **9** went unanswered because of rate limits. None of the eval phrases appear in the LLM prompt.

## How it works

- **`calculator.py`** builds the cost table. The UK tax T is solved by iteration, because the tax the employer pays is itself taxable: T = UKTax(I + T). It repeats until the change is under a penny, and tax on tax is reported as T − UKTax(I).
- **`group.py` and `selection.py`** estimate every employee. They then pick the team: highest priority first, cheapest on ties, with swaps until the team fits the budget. Each person's earliest start is the latest of: their availability, today plus their notice period, and today plus 3 weeks for the visa.
- **`analytics.py`** summarises the saved team. **`immigration.py`** holds visa routes, fees and timelines.
- **`rules.py`** holds every rate, threshold and `Source` in one place, so no figure is typed into a view or template.
- **`voice_intent.py`** sorts a spoken question into one of 11 intents (LLM first, keywords as fallback). `voice.js` then answers from data the page already has.

See [docs/design.md](docs/design.md) for the design and [docs/sources.md](docs/sources.md) for the research notes.

## Key assumptions

- **Social security:** employees stay in the Swiss scheme under a PDA1 certificate, so no UK employer or Class 1A National Insurance is due.
- **Hypothetical Swiss tax** comes from the ESTV calculator (2026, Zurich, single, no church tax), interpolated by income. It can be overridden for an individual.
- **Relocation:** the £8,000 exemption is shared between moving costs and temporary housing.
- **Priority** is supplied by the client, for example a performance rating. The mock data uses made-up scores.
- **Assignment length** is fixed at two years.

## Limitations

- One direction only: Switzerland to the UK. Scottish tax bands aren't modelled.
- The employee data is mock data. The saved team is held in the browser session, not in user accounts.
- The ESTV calculator has no permanent result links, so the Swiss tax citation opens the calculator rather than a specific result.
- Scroll-to-text highlighting works when a link is clicked, in Chromium browsers.

## Use of AI

I used Claude to research and verify UK and Swiss tax and immigration rules against official sources, to explain Django and tax concepts, to plan each step, to review my code in words, and to check every citation link. All code was written by me. Claude also formatted this README, which I reviewed and edited.

## Loom walkthrough

- Loom walkthrough (Old): https://www.loom.com/share/51bc5fa060084ea68a5151469720d99e 
