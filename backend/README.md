# TripMind AI – Backend

Multi-agent AI travel planner (university prototype). FastAPI + CrewAI + SQLite.
All hotels are fictional and all prices, fares and weather are **sample data in PKR**. Nothing is booked or paid.

## 1. Quick start (Windows)

You need **Python 3.11**: https://www.python.org/downloads/ (tick "Add python.exe to PATH").
Unzip the project, open **Command Prompt** inside the `backend` folder and run:

```bat
py -3.11 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

A ready `.env` (mock mode) is already included, so `copy` may ask to overwrite it: answer `N`.
In PowerShell the activate command is `venv\Scripts\Activate.ps1`. If PowerShell blocks it, use Command Prompt.

Open **http://localhost:8000/docs** (Swagger). To test: `POST /api/plan` → *Try it out* → use a **future**
`start_date` → *Execute* → copy `plan_id` → paste it into `GET /api/plans/{plan_id}`.
Swagger shows SSE only after the stream has ended; to watch it live use `curl -N http://localhost:8000/api/plans/PLAN_ID/events`.

Run the tests: `python -m pytest`

## 2. Mock mode and live mode

| | Mock (`LLM_MODE=mock`) | Live (`LLM_MODE=live`) |
|---|---|---|
| Who decides | Rules in `utils/fallback.py` | Five CrewAI agents with Gemini or Groq |
| API key / internet | Not needed | Needed |
| Best for | Demo and development | Showing real AI agents |

**In mock mode no AI is used.** Say this openly in the viva; each agent in the response has
`"source": "ai"` or `"source": "rules"`, so it is always visible.

To use live mode, edit `.env` and restart the server:

```
LLM_MODE=live
LLM_PROVIDER=gemini
LLM_MODEL=<current model name from the provider's website>
GEMINI_API_KEY=<your key>
```

- Gemini key: https://aistudio.google.com/apikey – models: https://ai.google.dev/gemini-api/docs/models
- Groq key: https://console.groq.com/keys – models: https://console.groq.com/docs/models (`LLM_PROVIDER=groq`, `GROQ_API_KEY=...`).
  Choose a model that supports tool use.
- One plan needs roughly 12–20 AI calls, because agents call tools. Free tiers have limits per minute and per day.
- If the key is wrong, the quota ends or the answers are invalid, the plan is finished with rules:
  `fallback_used` becomes `true` and `assumptions` tells why.

Every setting is explained in `.env.example`.

## 3. How a plan is made

1. The request is validated and saved; the API returns `plan_id` immediately.
2. **Coordinator** writes instructions for the other agents.
3. **Transport and Hotel** picks one route and one hotel.
4. **Activities** fills the slots in which the travellers are really at the destination.
5. **Weather** writes the summary, packing list and tips.
6. `costs.py` calculates every amount; **Budget** reviews the result.
7. Over budget? Up to 3 rounds: hotel one tier down → cheaper transport → free places → cheaper food.
   Python recalculates after every change.
8. **Coordinator** writes the title and summary; the plan is saved.

How invented data is prevented: agents read the data with CrewAI tools, answer in JSON, Pydantic checks the format,
every ID is checked against the dataset, and amounts in AI text must be amounts that Python calculated.
An invalid answer is sent back with the reason (at most two retries), then rules take over.

## 4. API

| Method and path | Purpose | Success |
|---|---|---|
| `GET /health` | Server and database status | 200 |
| `GET /api/options` | Cities, interests, styles, limits, sample trips | 200 |
| `POST /api/plan` | Start planning | 202 + `plan_id` |
| `GET /api/plans/{id}` | Status, five agents, final `result` | 200 |
| `GET /api/plans/{id}/events` | Live progress (SSE) | 200, or 204 when nothing is left |
| `GET /api/plans` | Saved trips, newest first | 200 |
| `DELETE /api/plans/{id}` | Delete a trip | 200 |

Request body:

```json
{"from": "Lahore", "to": "Hunza", "start_date": "2027-01-10", "days": 5, "travelers": 2,
 "budget": 80000, "style": "balanced", "interests": ["adventure", "nature"]}
```

Plan status: `pending` → `running` → `completed` or `failed`. Agent status: `idle`, `working`, `done`, `failed`.
A plan that is over budget is still `completed`; check `result.budget.within_budget`.

Every error looks like this (404 unknown ID, 422 invalid input, 500 server problem):

```json
{"error": {"code": "validation_error", "message": "Please correct the highlighted fields",
           "details": [{"field": "days", "message": "Input should be less than or equal to 10"}]}}
```

SSE event types: `plan_started`, `agent_started`, `agent_progress`, `agent_completed`, `optimization_started`,
`optimization_round`, `plan_completed`, `plan_failed`. Example for React:

```js
const source = new EventSource(`http://localhost:8000/api/plans/${id}/events`);
source.addEventListener("agent_completed", (e) => console.log(JSON.parse(e.data)));
source.addEventListener("plan_completed", () => source.close()); // then GET /api/plans/{id}
source.addEventListener("plan_failed", () => source.close());
```

Polling `GET /api/plans/{id}` every two seconds works too. Both read the same database rows.

## 5. Folder structure

```
backend/
├── .env, .env.example, .gitignore, requirements.txt, pytest.ini, README.md
├── app/
│   ├── main.py            start-up, CORS, error handling, /health
│   ├── config.py          settings from .env
│   ├── agents.py          five CrewAI agents, tools, prompts, few-shot examples
│   ├── planner.py         the complete workflow and the final response
│   ├── context.py       * data shared by the agents during one plan
│   ├── costs.py           all money formulas (Decimal)
│   ├── database.py        SQLite connection and sessions
│   ├── models.py          tables: trips, agent_progress, plan_events, plan_results
│   ├── schemas.py         Pydantic models
│   ├── exceptions.py
│   ├── api/               options.py, plans.py, events.py (SSE)
│   ├── services/
│   │   ├── agent_service.py       AI answer → checks → retries → rules
│   │   ├── budget_service.py      optimisation rounds
│   │   ├── trip_service.py        background work, saved trips
│   │   ├── progress.py          * agent progress used by polling and SSE
│   │   ├── weather_service.py   * local weather or Open-Meteo
│   │   └── evaluation_service.py  metrics, comparison, report
│   ├── utils/
│   │   ├── data_loader.py, validators.py, json_parser.py
│   │   ├── fallback.py            rule-based version of every agent
│   │   └── itinerary.py         * travel time, slots and opening hours
│   └── data/              JSON datasets (evaluation_trips.json is extra *)
├── reports/             * evaluation reports
└── tests/                 pytest files and fake_llm_server.py *
```

`*` = added to the requested structure so that each file keeps one responsibility.

## 6. Evaluation

```bat
python -m app.services.evaluation_service
```

It measures budget success, completeness, interest matching, valid IDs, travel-time consistency and generation time
for 12 requests, and writes `reports/evaluation_mock.md` or `reports/evaluation_live.md` (plus JSON).

- **The included mock report contains no AI.** It compares the rules with and without the budget loop.
- **Multi-agent vs. single AI prompt** (required by the proposal) needs live mode and your key.
  To save quota: `python -m app.services.evaluation_service --limit 3 --pause 60`
- Plans marked as fallback were partly made by rules. Do not present them as pure AI results.

## 7. Decisions where the documents differ

| Topic | Proposal | Build guide | This backend |
|---|---|---|---|
| Progress | SSE | Polling | Both |
| Weather | Open-Meteo or sample | JSON | JSON, Open-Meteo optional |
| Structure | – | One file per part | Modular, as in the development prompt |
| Plan status | – | `running` / `done` | `pending` / `running` / `completed` / `failed` |
| Travel style | adventure, relaxed, family... | budget, balanced, comfort | Guide's styles; the others are interests |
| Database | Saved trips | Saved trips | SQLite through SQLAlchemy |
| Evaluation | Required | Not mentioned | Included |

Other decisions: a route from a city to itself does not exist, so there are 19 city pairs. Two travellers share a room.
Departure is at 08:00 on day 1 and the return ends by 22:00 on the last day, so long journeys reduce sightseeing time.

## 8. Known limitations

- Prices, hours, fees, coordinates and weather are approximate and were written for this prototype. Check them before
  using them for anything other than a demo.
- Some activities are not realistic in every season (for example boating in winter); only a warning is given.
- Visits are at most 3.5 hours, so full-day trips such as Deosai or Khunjerab are not included.
- Each destination has 12–13 places. Long trips therefore contain free time, and with a very low budget
  a trip of about 7 days or more can have days without a planned activity.
- AI answers differ between runs and depend on the model and the free-tier limits.
- No login: everyone who can reach the server sees all trips. Use it on your own computer only.
- Run one server process. Plans that were running during a restart are marked as failed.

## 9. Common problems

| Problem | Solution |
|---|---|
| `ModuleNotFoundError` | Activate `venv`, then `pip install -r requirements.txt` |
| `No module named app` | Run commands inside the `backend` folder |
| Port 8000 is busy | Close the other server or use `--port 8001` |
| "Start date cannot be in the past" | Use a future date |
| Browser shows a CORS error | Add the frontend address to `CORS_ORIGINS` |
| Every agent shows `rules` in live mode | Check key, `LLM_MODEL` and quota; see the server window |
