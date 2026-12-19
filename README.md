# Mizan ⚖️ ميزان — SME Cashflow Copilot

Upload a bank-statement CSV and get instant cashflow clarity: automatic
transaction categorization (Arabic + English), monthly cashflow, recurring
commitments, a 90-day forecast, and anomaly flags — built for Saudi
freelancers and small businesses.

[![Live demo](https://img.shields.io/badge/Live_demo-GitHub_Pages-0f766e)](https://abdulaziz-aleissa.github.io/mizan/?demo=1)

**▶ [Try the live demo](https://abdulaziz-aleissa.github.io/mizan/?demo=1)** —
a static GitHub Pages build serving the bundled synthetic dataset (no server
needed). CSV upload of your own statement needs the full app: run the backend
locally or with Docker (below).

**No banking credentials, ever.** Mizan works from exported statement CSVs,
and uploaded data is processed in memory only — never written to disk.

> All demo data in this repo is fully synthetic: an invented Riyadh design
> studio with invented clients and amounts. See `data/generate_demo.py`.

## Features

- **Flexible CSV parser** — signed-amount or debit/credit layouts, Arabic or
  English headers, Arabic-Indic digits, multiple date formats and delimiters.
- **Hybrid categorization** — transparent keyword rules (Arabic + English)
  first, then a TF-IDF + logistic-regression classifier trained on a bundled
  labeled sample, with confidence scores and an honest "Other" fallback.
- **Cashflow summary** — income, expenses, net, top expense categories,
  monthly series, and recurring-payment detection with next-expected dates.
- **90-day forecast** — explainable mean baseline + capped-trend projection
  with documented limitations, returned by the API and shown in the UI.
- **Anomaly detection** — possible duplicate charges and expenses far above
  their category median.
- **Dashboard** — React + TypeScript UI with summary cards, monthly chart,
  category breakdown, forecast and anomaly panels, and a transactions table.

## Architecture

```mermaid
flowchart LR
    subgraph Frontend["Frontend — React + TypeScript + Vite"]
        UI[Dashboard UI]
    end
    subgraph Backend["Backend — FastAPI"]
        API[REST API]
        Parser[Statement parser]
        Cat[Categorizer<br/>rules + scikit-learn]
        Analytics[Summary & recurring]
        Forecast[Forecast]
        Anomalies[Anomalies]
        Store[(In-memory<br/>dataset store)]
    end
    CSV[Statement CSV] --> UI
    UI -->|upload / demo| API
    API --> Parser --> Cat --> Store
    Store --> Analytics --> API
    Store --> Forecast --> API
    Store --> Anomalies --> API
    API -->|JSON| UI
```

### Key decisions & trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| Rules before ML | Auditable labels for money data; rules cover the obvious 80% | Rules need maintenance as new merchants appear |
| Character n-gram TF-IDF | Handles Arabic morphology and typos better than word tokens | Less interpretable than word features |
| In-memory storage | Statements are sensitive; nothing touches disk in the MVP | Datasets vanish on restart; swap `store.py` for SQLite/Postgres later |
| Mean + capped trend forecast | Explainable to a non-technical owner; can't extrapolate absurdly; simple to audit | Misses seasonality (Ramadan/Eid, annual renewals) |
| No chart library | One SVG bar chart doesn't justify a dependency | Richer charts would need one later |

## Quickstart

### Backend

```bash
cd backend
python3 -m venv ../.venv
../.venv/bin/pip install -r requirements.txt
../.venv/bin/uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173 (proxies /api to :8000)
```

Open the app and click **Load demo data**, or upload your own statement CSV
(headers like `Date, Description, Amount` or `التاريخ, الوصف, المبلغ`).

### Docker

```bash
docker compose up --build
# Frontend: http://localhost:5173   API: http://localhost:8000
```

### Tests

```bash
cd backend
../.venv/bin/python -m pytest tests -q
```

## API overview

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service status |
| POST | `/api/upload` | Upload statement CSV (multipart `file`) |
| POST | `/api/demo` | Load the synthetic demo dataset |
| GET | `/api/datasets/{id}/transactions` | Categorized transactions |
| GET | `/api/datasets/{id}/summary` | Totals, categories, monthly series, recurring |
| GET | `/api/datasets/{id}/forecast` | 30/60/90-day projection + limitations |
| GET | `/api/datasets/{id}/anomalies` | Duplicates & unusually large expenses |

Interactive docs at `http://localhost:8000/docs` when the backend is running.

## Model approach & honest limitations

- The classifier trains at startup on `data/training_transactions.csv`
  (59 labeled examples). That is a **seed sample, not a production dataset**:
  expect it to generalize to similar descriptions, not to every Saudi bank's
  narration style. Growing this labeled set is the highest-leverage improvement.
- Confidence below 0.45 falls back to "Other"/"Income" instead of guessing.
- The forecast is a planning aid, not a prediction: it cannot see upcoming
  invoices or one-off costs, and it does not model seasonality.
- Anomaly thresholds (duplicate within 3 days; ≥3× category median) are
  heuristics tuned for review, not fraud detection.

## Screenshots

![Mizan demo walkthrough](docs/screenshots/demo.gif)

![Mizan dashboard — synthetic demo data](docs/screenshots/dashboard.png)

| Mobile |
|---|
| ![Mizan dashboard on mobile](docs/screenshots/dashboard-mobile.png) |

_Screenshots show the bundled synthetic demo dataset (income 302,481 SAR,
expenses 215,590 SAR, net 86,891 SAR over Jul–Dec 2026)._

## Roadmap

- [ ] Persist datasets in SQLite with per-user accounts and auth
- [ ] Larger labeled Arabic/English training set + model evaluation report
- [ ] PDF statement parsing
- [ ] VAT (ZATCA) summary export for quarterly filing
- [ ] Seasonality-aware forecast (Ramadan/Eid effects)
- [x] Deployed public demo with seeded data (GitHub Pages static build)

## Project structure

```
mizan/
├── backend/            # FastAPI app (parser, categorizer, analytics, forecast, anomalies)
│   ├── app/
│   └── tests/          # pytest suite
├── frontend/           # React + TypeScript + Vite dashboard
├── data/               # Synthetic demo statement + labeled training sample + generator
├── docs/screenshots/   # Dashboard screenshots + demo GIF
├── docker-compose.yml
└── .github/workflows/  # CI: backend tests + frontend build
```

## License

MIT — see [LICENSE](LICENSE).
