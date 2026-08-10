<div align="center">

# ComplianceOS

**Agentic regulatory intelligence for Indian MSMEs and FinTechs**

[![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-0.5-ff6b35?style=flat-square)](https://trychroma.com)
[![Groq](https://img.shields.io/badge/Groq-LLaMA_3.3_70B-f55036?style=flat-square)](https://groq.com)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)

_A structured agentic system that maps business facts to regulatory obligations — deterministic rules decide, retrieval grounds, the LLM only explains._

[Quick Start](#quick-start) · [Try the Demo](#try-it-in-60-seconds) · [Architecture](#architecture--why-it-looks-like-this) · [Agents](#the-pipeline) · [Auth](#authentication) · [API](#api-reference)

</div>

---

## Why this exists

Indian MSMEs and early-stage FinTechs sit at the intersection of GST, RBI, MSME law, MCA, and PF/ESI — with no compliance function to watch any of it. A founder crosses ₹5 Cr turnover and e-invoicing becomes mandatory overnight. A digital lending feature ships and RBI's Digital Lending Directions apply immediately. Nobody finds out until a penalty notice arrives.

Generic AI makes this worse, not better — a chatbot will summarize regulation fluently and hallucinate confidently on the one number that actually carries a penalty. ComplianceOS is built on the opposite bet: **separate the part that must never be wrong from the part that's allowed to be a language model.**

```
Rule engine   →  decides what applies        (pure Python, confidence = 1.0, no LLM)
RAG layer     →  retrieves supporting text    (grounded, cited)
LLM           →  explains and prioritises     (narrow, controlled scope)
```

The LLM never decides whether an obligation is triggered. It only narrates a decision that deterministic logic already made. That single design choice is the whole point of the project.

---

## Try it in 60 seconds

Once the server is running, sign up and paste in this demo business — it's tuned to trigger both a GST obligation and an MSME benefit in one pass, so the dashboard isn't empty:

| Field                     | Value                    |
| ------------------------- | ------------------------ |
| Business Name             | Sahyadri Fabtech Pvt Ltd |
| Entity Type               | Private Limited          |
| Industry                  | Manufacturing            |
| State                     | Maharashtra              |
| Annual Turnover           | **₹5.2 Cr**              |
| Plant / Machinery         | ₹0.9 Cr                  |
| B2B Sales %               | 85                       |
| Has GSTIN                 | ✅                       |
| Udyam Registration (MSME) | ✅                       |
| Files E-Invoices          | ❌                       |

Turnover just above ₹5 Cr with e-invoicing still off triggers `GST-003` (mandatory e-invoicing, currently non-compliant) — the easiest rule in the system to explain out loud. Udyam registration ON surfaces the MSME 45-day payment-protection benefit at the same time, so you see an obligation and a benefit side by side. Then open **Scenario Simulator** and slide turnover to ₹52 Cr to watch the MSME classification jump from Micro to Small in real time.

Or use the **Quick fill** pills on the Register Business page for a FinTech/NBFC or IT Startup profile instead.

---

## Architecture — why it looks like this

```mermaid
flowchart TD
    U[("Founder / Operator")] --> AUTH["Auth\nJWT + bcrypt, per-user isolation"]
    AUTH --> UI[Dashboard UI]
    UI --> API["FastAPI\nbusiness · analysis · alerts · reports"]
    API --> ORCH["Orchestrator\nplain Python — no LangGraph/CrewAI"]

    ORCH --> PG["Profile Guardian\nvalidates · derives MSME class"]
    ORCH --> MON["Monitor Agent\nregulatory alerts · corpus init"]
    ORCH --> ANL["Analyst Agent ★\nrule engine · RAG · risk score · LLM"]
    ORCH --> ACT["Action Agent\naction items · escalations · HTML report"]
    ORCH --> SIM["Simulation Agent\nwhat-if scenarios · obligation delta"]

    ANL --> TH["Deterministic Threshold Engine\nconfidence = 1.0 — zero LLM involvement"]
    ANL --> RAG["RAG Pipeline\nChromaDB + MiniLM embeddings"]
    ANL --> LLM["LLM Provider\nGroq · Ollama fallback"]
    SIM --> TH

    TH --> DB[("SQLite — WAL mode\nusers · businesses · obligations · audit_log")]
    RAG --> VDB[("ChromaDB — regulatory corpus")]

    style ANL fill:#185FA5,color:#fff,stroke:#0C447C
    style TH fill:#993C1D,color:#fff,stroke:#712B13
    style AUTH fill:#3C6B35,color:#fff,stroke:#2B4D26
```

Three decisions define this system more than any others:

**No LangGraph, no CrewAI.** The orchestrator is hand-written Python — a fixed sequence with per-step error isolation, not an LLM-driven router deciding what happens next. LangChain shows up only as a thin client for the LLM call, embeddings, and the ChromaDB wrapper — never for control flow. In a domain where a wrong routing decision has legal weight, predictable sequencing beats adaptive autonomy.

**Rules are data, not code.** Every compliance rule is a row in the `thresholds` table — condition, operator, value, penalty, citation. Adding a new rule is a SQL insert, not a deploy. The engine that evaluates them is pure Python with zero model calls, which is why every triggered obligation carries `confidence = 1.0` — it isn't a guess.

**The audit log never lies to you later.** `audit_log` is append-only by construction — no code path updates or deletes from it. Every agent action, every rule trigger, every LLM call is a permanent row. If a business asks "why did the system say this," the answer is always reconstructable.

---

## The pipeline

| Agent                | Job                                                                                                                            | LLM involvement                  |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| **Profile Guardian** | Validates the profile, flags inconsistencies (e.g. NBFC license with ₹0 loan portfolio), derives MSME classification           | None                             |
| **Monitor**          | Matches recent regulatory updates to the business, initialises the ChromaDB corpus                                             | None                             |
| **Analyst** _(core)_ | Runs the threshold engine → retrieves grounding clauses via RAG → generates a plain-English summary of results already decided | Explanation only, after the fact |
| **Action**           | Converts triggered obligations into a prioritized, dated action plan and generates the HTML report                             | None                             |
| **Simulation**       | Re-runs the same deterministic engine on a hypothetical future profile and diffs the result                                    | Narrative explanation only       |

Every step runs inside its own try/except in the orchestrator — if Monitor fails, the pipeline continues with empty monitor data instead of dying, and the failure is logged with whatever recovery action was taken.

---

## Authentication

Every business belongs to exactly one user, enforced at the query level — not hidden in the UI.

- **Signup/login**: email + password, bcrypt-hashed (never stored plain), JWT issued on login (7-day expiry)
- **Every business-scoped route** requires `Authorization: Bearer <token>` and filters by the authenticated user's ID inside the SQL query itself — `WHERE user_id = ?`, not a client-side filter someone could bypass by hitting the API directly
- **Session storage**: token kept in `sessionStorage`, not `localStorage` — cleared when the tab closes, smaller exposure window on a shared machine

```
POST /api/auth/signup   { email, password, full_name } → { access_token, user_id }
POST /api/auth/login    { email, password }             → { access_token, user_id }
```

This wasn't in the original prototype — it was added specifically so the system could honestly be called multi-user rather than single-tenant demo software.

---

## Deterministic Threshold Engine

24 seeded rules across 6 regulators, each with a real Indian regulatory citation:

| Regulator | Rules | Focus                                                          |
| --------- | ----- | -------------------------------------------------------------- |
| GST       | 8     | Registration · E-Invoicing · Filing · Audit · E-Way Bill · TDS |
| RBI       | 8     | Digital Lending (5) · NBFC Compliance (3)                      |
| MSME      | 4     | Registration · Payment Protection · Classification             |
| PF/ESI    | 2     | Labour Compliance                                              |
| MCA       | 1     | Annual Compliance                                              |
| SEBI      | 1     | Listing Obligations                                            |

Rule evaluation is a plain condition check — `business_field <operator> threshold_value` — with an optional second AND-condition per rule. No inference, no ambiguity, no model in the loop.

---

## Tech Stack

| Layer          | Technology                               | Role                                              |
| -------------- | ---------------------------------------- | ------------------------------------------------- |
| API            | FastAPI 0.115                            | Routing, Pydantic validation, lifespan hooks      |
| Auth           | PyJWT, bcrypt                            | Stateless session tokens, password hashing        |
| Database       | SQLite 3 (WAL mode)                      | Users, profiles, obligations, immutable audit log |
| Vector store   | ChromaDB 0.5                             | Regulatory clause retrieval                       |
| Embeddings     | `sentence-transformers/all-MiniLM-L6-v2` | Local, no API call                                |
| LLM (primary)  | Groq — LLaMA-3.3-70B                     | Executive summary, top-action narrative           |
| LLM (fallback) | Ollama (local)                           | Offline operation, no API key needed              |
| Frontend       | HTML / CSS / JS                          | No framework — single-page app shell              |

LangChain is a thin client here, not an orchestration layer — see [Architecture](#architecture--why-it-looks-like-this) above for why that distinction is deliberate.

---

## Quick Start

```bash
git clone https://github.com/Vedika-Sd/ComplianceOS-v1.git
cd ComplianceOS-v1
pip install -r requirements.txt

echo "GROQ_API_KEY=your_groq_api_key_here" > .env
echo "GROQ_MODEL=llama-3.3-70b-versatile" >> .env
echo "JWT_SECRET=$(python -c 'import secrets;print(secrets.token_hex(32))')" >> .env

uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000` → sign up → paste the [demo profile](#try-it-in-60-seconds) above.

**Offline mode:** omit `GROQ_API_KEY`. The rule engine and RAG retrieval work fully without it — LLM steps fall back to a deterministic rule-based summary instead of failing.

### Create a profile and analyze it

```python
import requests

base_url = "http://localhost:8000"

signup = requests.post(f"{base_url}/api/auth/signup", json={
    "email": "owner@example.com",
    "password": "a-strong-password",
    "full_name": "Business Owner",
}).json()
headers = {"Authorization": f"Bearer {signup['access_token']}"}

business = requests.post(f"{base_url}/api/business/", headers=headers, json={
    "business_name": "QuickLend FinTech Pvt Ltd",
    "entity_type": "Private Limited",
    "industry": "Digital Lending / NBFC",
    "state": "Karnataka",
    "annual_turnover_cr": 12.5,
    "b2b_sales_pct": 30,
    "has_gstin": True,
    "has_nbfc_license": True,
    "uses_lsp": True,
    "has_digital_lending_app": True,
    "loan_portfolio_cr": 45.0,
    "employee_count": 120,
}).json()

result = requests.post(
    f"{base_url}/api/analysis/{business['business_id']}"
).json()
print(result["risk_score"])
```

---

## API Reference

| Method | Endpoint                       | Auth | Description             |
| ------ | ------------------------------ | ---- | ----------------------- |
| `POST` | `/api/auth/signup`             | —    | Create account          |
| `POST` | `/api/auth/login`              | —    | Get JWT                 |
| `POST` | `/api/business/`               | ✅   | Create business profile |
| `GET`  | `/api/business/`               | ✅   | List _your_ businesses  |
| `POST` | `/api/analysis/{id}`           | ✅   | Run full agent pipeline |
| `GET`  | `/api/analysis/dashboard/{id}` | ✅   | Dashboard payload       |
| `POST` | `/api/analysis/simulate/{id}`  | ✅   | Scenario simulation     |
| `GET`  | `/api/reports/{id}/audit`      | ✅   | Full audit trail        |
| `GET`  | `/api/health`                  | —    | Health check + DB stats |

Interactive docs: `http://localhost:8000/docs`

---

## Honest limits

---

## Author

**Vedika Sardeshmukh** — AI/ML Engineer, B.Tech (AI & ML)

[![LinkedIn](https://img.shields.io/badge/LinkedIn-vedika--sardeshmukh-0077B5?style=flat-square&logo=linkedin)](https://www.linkedin.com/in/vedika-sardeshmukh/)
[![GitHub](https://img.shields.io/badge/GitHub-Vedika--Sd-121011?style=flat-square&logo=github)](https://github.com/Vedika-Sd)

<sub>ComplianceOS is not a substitute for legal or regulatory advice. It's a decision-support tool for teams who need to understand their compliance exposure before engaging counsel.</sub>

</div>
