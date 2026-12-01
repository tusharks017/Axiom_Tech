# 🧬 PharmaLead AI

> AI-powered lead management and sales intelligence platform for the **Life Sciences & Pharmaceutical** industry.

---

## Overview

PharmaLead AI captures, enriches, qualifies, scores, and assigns pharmaceutical leads.  
It predicts conversion probability, detects duplicates, recommends the best sales representative, suggests the next best action, and provides a GenAI-powered sales copilot — all behind a compliance-aware RBAC layer.

### Core Workflow

```
Lead Capture → Enrichment → Duplicate Detection → AI Qualification → Lead Scoring
→ Conversion Prediction → Smart Rep Assignment → Next Best Action
→ Opportunity Management → GenAI Sales Copilot → Analytics Dashboard
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | React · TypeScript · Vite · Tailwind CSS · Recharts · Axios |
| Backend | Python · FastAPI · Pydantic · SQLAlchemy · Uvicorn |
| Database | PostgreSQL 16 |
| AI / ML | Pandas · NumPy · Scikit-learn · XGBoost · SHAP · Joblib |
| NLP | spaCy · Sentence Transformers |
| GenAI | OpenAI API (structured outputs · function calling) |
| Auth | JWT · OAuth2 · RBAC (Admin / Manager / Representative) |
| Infra | Docker · Docker Compose · GitHub |

---

## Quick Start

### Prerequisites

- **Docker & Docker Compose** (recommended)
- Or: Python 3.12+, Node.js 20+, PostgreSQL 16

### 1 — Start PostgreSQL

```bash
docker compose up db -d
```

### 2 — Run the Backend

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: [http://localhost:8000/api/docs](http://localhost:8000/api/docs)

### 3 — Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

App: [http://localhost:5173](http://localhost:5173)

### 4 — Or run everything with Docker Compose

```bash
docker compose up --build
```

### Add demo leads without resetting existing data

After the database has been initialized and seeded with organizations/products,
append 100 deterministic demo leads:

```bash
python -m database.seeds.add_demo_leads --count 100
```

Use `--count 250` for a larger demo. Re-running the same command does not
duplicate the generated records. High and critical-priority leads remain
unassigned so they can be routed from the manager dashboard.

---

## Project Structure

```
pharmalead-ai/
├── frontend/          # React + TypeScript + Vite
├── backend/           # FastAPI + SQLAlchemy
│   └── app/
│       ├── api/       # Route handlers
│       ├── core/      # Config, security, DB session
│       ├── models/    # SQLAlchemy ORM models
│       ├── schemas/   # Pydantic schemas
│       └── services/  # Business logic
├── ml/                # ML pipelines & trained models
├── genai/             # Prompt templates & tool definitions
├── database/          # SQL migrations & seed data
├── docs/              # Documentation
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Lead Intelligence API

Lead enrichment and duplicate checks are available on captured leads:

```http
POST /api/leads/{lead_id}/enrich
POST /api/leads/{lead_id}/duplicate-check
```

Enrichment returns structured organization, location, therapeutic area, product
interest, department, purchase intent, engagement indicators, and business
potential. It derives values from existing lead fields, organization/product
records, notes, and interaction history; it does not overwrite CRM data.

Duplicate checks compare normalized email/phone first, then combine fuzzy
contact-name and organization similarity (plus optional embedding similarity).
A confidence of **0.78 or higher** is considered a duplicate. The service only
reports a match; it never merges records or sets `duplicate_of_id`.

The combined fuzzy confidence weights name similarity at 55%, organization
similarity at 35%, and a matching email domain at 10%; when embeddings are
enabled, semantic profile similarity contributes 20% of the final score.
Normalized email, phone, and exact name-plus-organization matches are high
confidence signals. False positives are possible for shared office phone
numbers, common names at the same organization, or contacts that share a
company email domain. Review reported matches before any manual merge.

The rule-based extraction and fuzzy comparison work without additional model
downloads. To enable spaCy entity recognition or Sentence Transformer profile
similarity, install the optional `spacy` and `sentence-transformers` packages,
download/cache the desired models, and set `NLP_SPACY_MODEL` and/or
`NLP_SENTENCE_TRANSFORMER_MODEL` in the backend environment. Missing optional
model configuration leaves those model-based signals disabled.

## Smart Representative Assignment

`POST /api/leads/{lead_id}/recommend-representative?top_n=5` returns an ordered
list of available, active representatives with capacity, an integer score from
0–100, score components, human-readable reasons, and the representatives that
were excluded. `GET /api/leads/{lead_id}/assignment-recommendation` provides the
same recommendation as a preview without creating an assignment.

Representative availability is data-driven. Each representative has an
`availability_status` (`AVAILABLE`, `ON_LEAVE`, or `UNAVAILABLE`) plus optional
inclusive `leave_start_date` and `leave_end_date` fields. A representative is
eligible only when the user is active, the status is `AVAILABLE`, the current
date is outside the leave period, the representative is below capacity, and the
territory is active. Leave status cannot be overridden by a manager; historical
assignments remain unchanged.

The deterministic score weights are territory (20), therapeutic/product
specialization (25), customer segment (15), availability (10), workload (15),
previous relationship (5), and historical performance (10). Performance assigns
80% of its weight to conversion rate and 20% to closed deals; workload points
fall linearly with utilization. Ties are resolved by remaining capacity and a
stable representative ID.

Recommendations exclude inactive users, unavailable representatives, full
workloads, and inactive territories. `POST /api/leads/{lead_id}/assign` accepts
an optional `representative_id` (omitting it selects the highest-ranked
candidate). Assignment history is retained in `assignments`; a re-assignment
deactivates the previous history row, updates workload counters, and stores the
score and reasons in the assignment reason and audit log.

Unavailable representatives are rejected by default. Overriding requires
`{"representative_id": "...", "override_unavailable": true}` plus a valid
manager/admin access token in the `Authorization: Bearer <token>` header. Tokens
must be HS256 JWTs with a `sub` containing the database user UUID and a future
`exp`; the role is resolved from the active database user, not token claims.
Configure a non-placeholder `SECRET_KEY` before using this override. Capacity,
inactive-user, and inactive-territory constraints cannot be overridden.
`GET /api/representatives/{id}/workload` returns active lead count, capacity,
and utilization. `GET /api/representatives/available` returns only currently
eligible representatives. `POST /api/leads/auto-assign` assigns all unassigned
high/critical-priority leads for a manager, redistributing work while respecting
capacity and returning explainable results. If no eligible representative exists,
the lead remains unassigned and the API returns `UNASSIGNED` with a manager-review
recommendation.

Enrichment response example:

```json
{
  "organization_name": "Northstar Biotech",
  "organization_type": "biotech",
  "location": "Boston, US",
  "therapeutic_area": "oncology",
  "product_interest": ["OncoShield mAb Panel"],
  "department": "Research & Development",
  "purchase_intent": "evaluating",
  "engagement_indicators": ["recorded_interactions:1", "pricing_interest"],
  "business_potential": "high"
}
```

For example, `POST /api/leads/{lead_id}/duplicate-check` returns:

```json
{
  "duplicate_detected": true,
  "confidence": 1.0,
  "matched_lead_id": "00000000-0000-0000-0000-000000000000",
  "matching_reasons": ["normalized_email_match"]
}
```

## API Endpoints (Phase 1)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Service health check |

---

## User Roles

| Role | Description |
|------|-------------|
| **Admin** | Full system access, user management, configuration |
| **Manager** | Team oversight, lead assignment, analytics |
| **Representative** | Own leads, activities, GenAI copilot |

---

## License

[MIT](LICENSE)
