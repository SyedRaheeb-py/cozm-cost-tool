# UK / Swiss Assignment Cost Tool

A Django web app that estimates what it costs an employer to send employees from Switzerland to the United Kingdom for a fixed two-year assignment under tax equalisation, using **2026/27** UK rules. It works for one person or for a group: for example, choosing 20 people out of 200 for a project, within a budget and a start date. Every tax and cost figure links to the official page it comes from, with the supporting passage highlighted.

## What changed in round 2

### 1. Front end
- New layout: a gradient header and tabs for **Cost estimate, Immigration and Sources**.
- **Group** and **Individual** modes. Individual has a name search (type part of a name, accents optional, keyboard friendly), a "find matches" card, and "Estimate someone not in the list".
- Team table: sort any column without reloading the page. Only the team is shown; "Other eligible people" is collapsed underneath, and people who can't take part are listed with the reason.
- Plain English throughout: tax treatment explained in tooltips, help text behind "i" icons, and "Fit" renamed **Priority (from the client)**.

**Why:** so it feels like a product and makes sense to a first-time user.

### 2. Citations
- Every link highlights the **whole passage** (sentence, bullet, table row or paragraph), not a fragment. All 48 links re-checked on 21 Dec 2026.
- Short source names with ↗, and hovering shows the quoted text.
- Every row has **"How was this calculated?"** in plain English; the gross-up also shows each round until it settles.
- Figures from the client (salary, bonus, exchange rate) are marked **Client input**, and group totals point to each person's cited breakdown.
- A **Sources** page lists every source by category, with what it's used for and when it was last checked.

**Why:** every number should be easy to check. It also answers Benjamin's point about highlighting whole paragraphs.

### 3. Multi-person estimate
- Set headcount, budget, start date and optional department, seniority or skills (several, comma-separated, e.g. "Python, Git": people need all of them).
- **Suggest team** ranks people by the client's priority, checks each person's earliest start (availability, notice period, about 3 weeks for the visa), and swaps people until the team fits the budget.
- **Update team**: tick or untick people to compare what a swap costs. The totals, Analytics and voice use your team.
- Clear messages when the inputs can't be met ("Only 9 can start by…", "Can't get under budget…").

**Why:** to cover "choose 20 of 200 within a budget and timeline".

### 4. Analytics
- On the **same page** as the estimate: click **Show analytics** to apply the filters and see the summary in place of the table, and use the **Team | Analytics** switch to flip between them for the same team.
- Total against budget, average cost, and where the money goes.
- How much of the UK tax is **tax on tax**.
- Cost by department, or by role when the team is from one department.
- The five most expensive people, each with the main reason.

**Why:** change a filter and see the cost and the summary together, without switching tabs.

### 5. Voice
- Ask "give me a summary", "are we within budget", "who is the most expensive", "what's the year one cost" or "show analytics". Answers match the page you're on.
- An LLM (Groq) only works out **what** was asked; every number comes from the app, and no employee data is sent. Keyword matching is the fallback.
- If no team is saved, asking on the Group page runs Suggest team first.
- **Eval** (`eval_voice`, 29 phrases): keywords 86%, LLM 95% of the 20 it answered (9 hit the free-tier rate limit).

**Why:** it's the idea from my interview, built so it can't make up numbers.

### Also changed
- **Data:** 200 mock employees loaded with `import_employees`, which checks every row and loads them all or none.
- **Immigration:** dependants' visa fees and health surcharge are added per person, by family.
- **Setup:** `.env` for secrets (`.env.example` lists the names), `requirements.txt` fixed.
- **Tests:** 79 tests pass, and the reference case is unchanged (£549,015.54, 1.78×).
- `docs/design.md` describes the original round 1 design.
- **Next step:** a "Confirm team" step that saves the team as an assignment, so later suggestions skip people who are already committed.
- **Team table:** an info tooltip on "Pick" explains how to swap people and compare costs.


## What it does

| Area | What you get |
|---|---|
| **Group estimate** | Set headcount, budget, target start date and optional department, seniority or skills (comma-separated). The tool suggests a team within budget, ranked by the client's priority score, and shows who can start in time. Compare people side by side, sort any column, swap people in or out and see the budget change. People who missed out are listed under "Other eligible people", and people who can't take part are listed with the reason. |
| **Individual estimate** | Search any employee by name or ID, or estimate someone not in the list. Each person gets a four-section cost table: home pay, assignment benefits, UK tax and employer charges (including the iterative gross-up), and Swiss deductions. It shows year 1, year 2, two-year totals and the multiple of home pay. |
| **Citations** | Each figure links to GOV.UK, HMRC manuals, legislation.gov.uk or Swiss federal sources. Each link opens the page and highlights the whole passage, using scroll-to-text fragments. A tooltip shows the quoted text, "How was this calculated?" explains every row in plain English and shows the gross-up rounds, and figures supplied by the client are marked "Client input". The **Sources** page lists every source by category, with what it's used for and when it was last checked. |
| **Analytics** | On the Group page: click **Show analytics** (or use the Team / Analytics switch). It shows total against budget, average cost, where the money goes (UK tax, benefits, immigration and so on), how much of the UK tax is tax on tax, cost by department (or by role when the team is from one department), and the five most expensive people with the reason for each. |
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

- Loom walkthrough (Latest): https://www.loom.com/share/e9b97eba4dc947d9ad25f7328206c89d
- Loom walkthrough (Old): https://www.loom.com/share/51bc5fa060084ea68a5151469720d99e 
