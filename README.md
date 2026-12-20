# MuleLens — synthetic network triage prototype

MuleLens is an educational, synthetic-data-only prototype exploring how transaction-network structure might support cross-institution analyst review. It uses six fictional institutions (Bank A–F), deterministic generated transactions, an explainable heuristic scorer, a label-independent temporal funnel-candidate finder, and a React/FastAPI demo UI.

> **Not a production fraud system.** No real customer data. No trained model. Scores are not calibrated probabilities or proof. Flags are prompts for human review only; never automate adverse action from this prototype.

## Honest scope

- The generator plants funnel-shaped synthetic patterns only; it does not establish detection of every possible pattern type.
- The account scorer uses simple rule-based graph features. It is not trained machine learning.
- Candidate patterns are generated from transaction topology and timing only. Ground-truth labels are read only inside `/api/eval`.
- Federated graph responses use truncated shared-salt HMAC tokens and grouped/bucketed edges, not raw account IDs. This is a prototype reduction of direct identifier exposure—not anonymization, PSI, secure aggregation, or production-grade privacy. Tokens remain linkable.
- Review/audit entries are in-memory and disappear when the backend restarts.
- Any reported evaluation metric applies only to the generated fixture and must not be generalized to real institutions or customer outcomes.

## Design direction

The interface uses a restrained electric-blue + slate palette, editorial hierarchy, and original network visualizations. It is inspired by the data-visualization focus and clean two-color palette documented for Awwwards Site of the Day [DeepBook](https://www.awwwards.com/sites/deepbook); it does not copy that site's artwork or components.

## Architecture

```text
Seeded synthetic generator ──> account + transaction inputs ──> heuristic scoring
                          └──> evaluation-only ground-truth labels ──> /api/eval
Account + transaction inputs ──> label-independent structural candidates
FastAPI ──> React UI
Federated graph route ──> HMAC-token nodes + grouped/bucketed directed edges
```

## Requirements

- Python 3.11+
- Node.js 20 LTS and npm

## Local setup on Windows PowerShell

From the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .\backend pytest httpx
Set-Location frontend
npm ci
Set-Location ..
```

If a virtual environment and npm packages are already installed, do **not** reinstall them unnecessarily. Activate the existing `.venv` and use the existing `node_modules` folder; run `npm ci` only after dependency files have changed or the install is broken.

## Run locally

Terminal 1 (backend):

```powershell
.\.venv\Scripts\Activate.ps1
Set-Location backend
$env:PYTHONPATH='.'
python -m uvicorn mulelens.api:app --host 0.0.0.0 --port 8000 --reload
```

Terminal 2 (frontend):

```powershell
Set-Location frontend
npm run dev
```

Open the Vite URL shown in the terminal. In local dev, Vite proxies `/api` to `http://127.0.0.1:8000`; browser code calls relative `/api` paths, never localhost for a second browser-side service. Set `VITE_DEV_API_TARGET` only if your local backend is elsewhere.

## Verify

Backend (from `backend`):

```powershell
$env:PYTHONPATH='.'
python -m pytest -q
```

Frontend (from `frontend`):

```powershell
npm run build
```

Smoke endpoints:

```text
GET /api/health
GET /api/summary
GET /api/graph?lens=bank:A
GET /api/graph?lens=federated
GET /api/eval?threshold=40
```

Inspect the complete federated graph response and confirm raw IDs are absent before exposing a hosted demo. Regression tests cover this route.

## Deployment configuration

The Dockerfile builds the frontend and serves it from FastAPI in the same Render web service. Use one Render service named `mulelens-api` (if available), repository root, Docker runtime, and health check `/api/health`. The single Render URL serves the website at `/` and API under `/api/*`. The frontend uses same-origin `/api` requests; no separate Vercel project or `VITE_API_URL` is required.

Set `MULELENS_CORS_ORIGINS` to the exact Render origin after the service URL is assigned and set `MULELENS_HMAC_SALT` server-side for the synthetic demo. CORS is not authentication, and the salt is not a production privacy solution. Hosted deployment has not been confirmed; verify provider build logs, `/api/health`, and the website before sharing the URL.

## Before any real-world use

This code is not ready for real account data or real financial decisions. It lacks secure aggregation/PSI, authentication/authorization, durable audit and retention controls, independent privacy/security review, representative and fairness evaluation, operational monitoring, and legal/compliance governance. A public synthetic demo is not a production financial product.
