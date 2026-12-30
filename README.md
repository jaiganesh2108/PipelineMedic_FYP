# PipelineMedic

A tool that detects data pipeline failures, fixes simple ones with rules, and uses AI only for unknown ones. Every SQL fix is tested first and needs a person's approval.

> **Status:** in development. The features below describe the planned design. No performance results are available yet.

## Why

When a data pipeline breaks, someone has to read logs, find the cause, write a fix and check it. PipelineMedic aims to shorten that work for students and small teams, using mostly open-source tools.

## How it works

```mermaid
flowchart TD
    A[Detect failure] --> B{Retry, rule or<br>past fix works?}
    B -- Retry works --> H[Close incident]
    B -- SQL fix found --> D[Test on a copy]
    B -- No --> C[AI drafts a fix]
    C --> D
    D -- Fails --> G[Needs a person]
    D -- Passes --> E{Person approves?}
    E -- No --> G
    E -- Yes --> F[Publish new version<br>and save the fix]
```

## Planned features

- [ ] Failure capture and grouping of repeated errors
- [ ] Late data and low row count detection
- [ ] Retries and rule-based recovery
- [ ] Reuse of approved fixes
- [ ] Local AI (Ollama) with optional cloud AI (OpenRouter)
- [ ] Masking of private values before cloud requests
- [ ] SQL safety checks and isolated testing
- [ ] Approval dashboard with versioning and rollback

## Tech stack

| Purpose | Tools |
| --- | --- |
| Pipelines | Python, Prefect, DuckDB |
| Storage | PostgreSQL, pgvector |
| Checks | Pandera, SQLGlot |
| AI | Ollama, OpenRouter (optional hosted service), Sentence Transformers |
| Classifier | scikit-learn |
| App | FastAPI, React, Docker |
| Security | Gitleaks, pip-audit, Semgrep, Trivy, OWASP ZAP, promptfoo, Presidio |

## Project structure

```text
pipelinemedic/
├── backend/
│   ├── app/
│   │   ├── api/          # login, incidents, approvals, metrics
│   │   ├── db/           # tables and migrations
│   │   ├── detect/       # failure and silent failure checks
│   │   ├── recover/      # retry, rules, fix memory, classifier
│   │   ├── ai/           # masking, providers, prompts
│   │   ├── safety/       # SQL gate, sandbox, replay, trust score
│   │   ├── publish/      # versions and rollback
│   │   ├── main.py
│   │   └── workflow.py
│   └── tests/
├── pipelines/            # Prefect flows and SQL
├── faults/               # fault scripts and labels
├── data/                 # synthetic data and expected results
├── evaluation/           # experiments and reports
├── frontend/             # React dashboard
├── docker-compose.yml
└── .env.example
```

## Getting started

These are the intended setup steps. They will work once the matching files are added.

You need Python, Node.js, Docker and Ollama.

```bash
git clone <your-repo-url>
cd pipelinemedic
cp .env.example .env
docker compose up -d          # PostgreSQL with pgvector
```

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e .
uvicorn app.main:app --reload
```

Frontend, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

## Safety rules

- AI-written SQL is limited to a single SELECT on allowed tables and functions.
- Fixes are tested on a copy, with no network and with resource limits.
- New SQL is never published without approval.
- Local AI is the default.

## Evaluation plan

At least 50 labelled faults, including ones not seen during development, will be run three times on each setup:

1. Retry only
2. Rules
3. Rules and classifier
4. Rules and local AI
5. Full system

We will report correct fixes, wrong fixes that passed the checks, recovery time and AI calls.

## Limitations

- A wrong fix can pass the tests, and a person can still approve it.
- Security checks cannot prove there are no weaknesses.
- Results on synthetic data may not apply to real pipelines.
- The first version supports SQL pipelines on DuckDB only.

## Roadmap

| Month | Goal |
| --- | --- |
| 1 | Base system and fault scripts |
| 2 | Recovery without AI |
| 3 | Safety and testing |
| 4 | AI and fix memory |
| 5 | Dashboard |
| 6 | Evaluation and delivery |

## License

Not chosen yet.

---
``` project structure
pipelinemedic/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── pyproject.toml
├── backend/
│   └── medic/
│       ├── config.py
│       ├── models.py            # shared Pydantic contracts
│       ├── orchestrator.py      # incident state machine
│       ├── detect/              # hooks.py, collector.py
│       ├── understand/          # fingerprint.py, rules.py, classifier.py
│       ├── retrieve/            # memory.py, embeddings.py
│       ├── repair/              # retry.py, resources.py, rename.py, llm.py, prompts/
│       ├── validate/            # staging.py, sql_gate.py, checks.py, replay.py, trust.py
│       ├── publish/             # versions.py, rollback.py
│       ├── audit/               # log.py
│       ├── db/                  # session.py, schema.sql
│       └── api/                 # main.py, routes/
├── pipelines/
│   ├── flows/                   # Prefect flows
│   └── sql/                     # transform SQL
├── data/
│   ├── generator.py             # synthetic data
│   └── warehouse/               # .duckdb files, git-ignored
├── faults/
│   ├── catalogue.yaml
│   ├── injector.py
│   └── expected/                # correct output per scenario
├── evaluation/
│   ├── run_experiments.py
│   ├── metrics.py
│   └── results/
├── dashboard/                   # React + Vite + Tailwind
│   └── src/{pages,components,api}/
├── tests/{unit,integration}/
└── docs/                        # architecture, API, decisions, report

```

--- 
