# Ticket Analytics Dashboard
Cleans messy IT ticket data with pandas, analyses SLA performance with SQL and shows it on a web dashboard, with an optional AI summary.

**Stack:** Python, pandas, SQLite, FastAPI, Google Gemini API, HTML/CSS/JavaScript

## Run
    python -m venv venv
    venv\Scripts\activate
    python -m pip install -r requirements.txt
    python -m uvicorn main:app

Open http://127.0.0.1:8000

## Notes
- All data is randomly generated: 520 raw rows (20 duplicates) become 500 clean tickets.
- Breach rate counts resolved tickets only.
- For the AI summary, put a Gemini API key in `key.txt` (git-ignored). Without it, a rule-based summary is shown.
