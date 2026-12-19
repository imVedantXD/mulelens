# MuleLens: human runbook from zero to a reviewable submission

This guide assumes you have never used a terminal. Follow the steps in order; do not skip the validation gates. This repository is a prototype, not a complete FIN06 implementation. The honest goal is to get a stable demo and clearly disclose what is missing—not to claim features or metrics that are not implemented.

## First: what you have and what you do not

You have a local project with a FastAPI API, synthetic data generation, HMAC token helper, a small React interface, draft project docs and a slide-generation script. You do **not** yet have a verified complete submission: the prior environment could not install dependencies or run tests. In particular, six pattern coverage, production-quality privacy, trained ML, durable review audit, full static fallback, Playwright screenshots, and a generated PPT have not been verified. The API's degree-only baseline is currently an illustrative constant and MUST NOT be represented as measured performance. Fix or remove it before sharing evaluation numbers.

Every claim in the README, deck, demo and application should match what actually runs. Keep the “synthetic data only” and “flags recommend human review” disclosures visible.

---

## Part A — Install the tools

### 1. Install Git

- **Windows:** install “Git for Windows” from `https://git-scm.com/download/win`; keep the default options. Open **Git Bash** after install.
- **macOS:** open Terminal and run `xcode-select --install`; if Git is still absent, install it from `https://git-scm.com/download/mac`.
- **Ubuntu/Debian:** `sudo apt update && sudo apt install -y git`.

Check: `git --version` should print a version.

### 2. Install Python 3.11

Install Python 3.11 from `https://www.python.org/downloads/` (Windows: tick **Add python.exe to PATH**) or use your OS package manager. Confirm:

```bash
python --version
```

It should say `Python 3.11.x`. On macOS/Linux, use `python3 --version` if `python` is not recognized. Python 3.13 may work but the pinned stack targets 3.11; use 3.11 for the least surprise.

### 3. Install Node.js LTS

Install the current LTS from `https://nodejs.org/`. Confirm:

```bash
node --version
npm --version
```

### 4. Put the project in a normal folder

Download the project folder from the workspace, or clone the GitHub repository after you create it. Open a terminal in the folder containing `Makefile`, `backend/` and `frontend/`.

Check the folder:

```bash
pwd
ls
```

On Windows PowerShell use `dir` instead of `ls`. You must see `Makefile`, `backend`, `frontend` and `README.md`. If you see a nested `mulelens/mulelens`, move into the inner folder.

---

## Part B — First local setup

### 5. Create an isolated Python environment

Run from the repository root:

**macOS/Linux/Git Bash:**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

**Windows PowerShell:**
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If PowerShell blocks activation, run this once in that terminal, then activate again:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

The prompt usually shows `(.venv)` when active. Re-activate it whenever you open a new terminal.

### 6. Install backend and deck dependencies

```bash
python -m pip install -e ./backend
python -m pip install pytest httpx python-pptx
```

Wait for the command to finish. If it errors, copy the **whole** error to a text file; do not ignore it. Corporate networks may block package downloads. Try a normal home network and repeat. Avoid mixing `sudo pip` with a virtual environment.

### 7. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

This needs internet access the first time. `node_modules` is local generated content; do not commit it or put it in the submission ZIP.

### 8. Run tests before launching

```bash
cd backend
python -m pytest -q
cd ..
```

A successful run ends with `passed`. If tests fail, do not deploy. Save the full output. The expected API import path used by tests is `PYTHONPATH=.` from backend; the equivalent root command is:

```bash
cd backend
PYTHONPATH=. python -m pytest -q
cd ..
```

The prewritten Makefile has `make test`; use the explicit command above if Make is not installed on Windows. Fix any test issues before the next step.

---

## Part C — Run the app locally (two terminal windows)

### 9. Start the backend

Open Terminal window 1, go to the repository root, activate `.venv`, then:

```bash
cd backend
PYTHONPATH=. python -m uvicorn mulelens.api:app --host 0.0.0.0 --port 8000 --reload
```

Keep this window open. Test the health page in a browser: `http://127.0.0.1:8000/api/health`. It should show JSON with `"status":"ok"`.

Optional API docs: `http://127.0.0.1:8000/docs`.

### 10. Start the frontend

Open Terminal window 2, go to the repository root:

```bash
cd frontend
npm run dev -- --host 0.0.0.0
```

Vite prints a local URL, often `http://localhost:5173/`. Open that URL. Check these manually:

- the amber **SIMULATION: synthetic data only** label is visible;
- Overview loads without a blank screen;
- Network opens and Bank A / Federated controls change the view;
- Evaluation loads, but do not quote results until the baseline is fixed and metrics independently checked;
- browser DevTools Console (F12 → Console) has no red errors.

If the frontend calls an incorrect API origin, create `frontend/.env.local` with:
```dotenv
VITE_API_URL=http://127.0.0.1:8000
VITE_USE_MOCKS=false
VITE_USE_STATIC=false
```
Restart Vite after changing env files. Never commit `.env.local` or credentials.

### 11. Verify frontend build

In a third terminal:
```bash
cd frontend
npm run build
```
A successful build creates `frontend/dist/`. Fix all TypeScript/build errors; do not rely on dev server success alone.

---

## Part D — Required technical cleanup before claiming evaluation results

### 12. Remove the fake baseline

Open `backend/mulelens/api.py` and find `@app.get('/api/eval')`. The `Degree-only` row presently returns fixed example values rather than values calculated from scores and labels. This violates the requirement not to fabricate metrics. Until replaced, remove that row and label the evaluation honestly as MuleLens-only. Do not show the placeholder numbers in the deck or talk.

For a real degree baseline, implement it inside the evaluation handler using only the ground-truth labels for metric calculation: make a candidate set using transaction degree and the requested threshold/calibrated top-k, calculate TP/FP/FN/TN from `labels`, and derive precision/recall/FPR with safe zero denominators. Keep this code entirely within evaluation. Add a test that recomputes the values from the same fixture. Never hardcode values such as `.5`, `.8` or `.08` as purported results.

### 13. Review the claims against the implementation

Before submission, personally verify each statement:

- **No raw IDs in federated payload:** current test checks a helper payload. Inspect actual API output too. Do not include `payload_example` raw IDs (it currently returns token-only rows, which is good) and test all rows.
- **Ground truth only for evaluation:** generator returns labels; feature/scoring functions accept only accounts and transactions. Keep it that way. Audit every future change.
- **Train seed 11:** there is no trained model in this prototype. Do not call it ML-trained or claim train/test model provenance. Remove misleading `train_seed` claims from API/docs unless a real seed-11 model is implemented and persisted.
- **P1-P6:** generator currently plants only funnel patterns, not all six. Never say all six have been validated.
- **Review/audit:** current `audit` is memory-only and is lost when the server restarts; do not promise durable or append-only disk audit yet.
- **HMAC:** shared-salt HMAC is a prototype tokenization mechanism, not PSI, secure aggregation, anonymization, or a production-grade privacy guarantee.
- **Metrics:** compute from the executed evaluation API only after fixing the baseline. Record the exact command, threshold and JSON output; preserve it with the submission.

If short on time, make the deck accurately say “prototype / synthetic demonstration” and show the running Lens Switch. Honest limitations are better than invented completeness.

---

## Part E — Generate the PowerPoint and evidence

### 14. Generate the seven-slide deck

From repo root, with `.venv` active:
```bash
python scripts/build_pptx.py
```
Confirm it exists:
```bash
ls -l submission/slides.pptx
```
Open it in PowerPoint, LibreOffice Impress or Google Slides. Count exactly 7 slides and check spelling, contrast, layout, notes and metrics. The current script creates concise dark slides but does not yet embed screenshots or fetch verified evaluation numbers. Update slide 4 to use real API output only; never paste placeholder metrics. If no trustworthy metric exists, report that evaluation is incomplete instead of making one up.

### 15. Capture screenshots (optional until Playwright is installed)

With the frontend server running, in another terminal:
```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/screenshots.py
```
Check `submission/screenshots/`. The current helper captures only Overview and Network, not every route or guaranteed before/after lens frames. If it fails, capture screenshots manually using browser full-screen at 1440×900 and save clearly named PNGs. Do not submit empty or misleading screenshots.

### 16. Package safely

Only after validation:
```bash
make package
```
Confirm `mulelens-submission.zip` exists and inspect it. Do not include `.venv`, `node_modules`, credentials, private files or user data. If `make package` fails on Windows, install Git Bash/zip or create a ZIP from the selected project folders in Explorer; exclude `.venv`, `frontend/node_modules`, `.git` and caches.

---

## Part F — GitHub: save and share the project

### 17. Create a GitHub account/repository

Go to `https://github.com/`, sign in, click **New repository**. Name it `mulelens-fin06`. Choose Public only if your team is comfortable publishing the code. Do not initialize with README if the local project already has one. Click **Create repository**.

### 18. Commit and push

In terminal at repo root:
```bash
git status
git add README.md Makefile backend frontend docs submission scripts Dockerfile render.yaml vercel.json .env.example
git commit -m "Prepare MuleLens FIN06 prototype"
```
If it says “nothing to commit”, check `git status`; changes may already be committed. Configure your identity if asked:
```bash
git config user.name "Your Name"
git config user.email "YOUR_GITHUB_EMAIL"
```
Then add the remote URL shown by GitHub (replace with your actual URL):
```bash
git remote add origin https://github.com/YOUR-USERNAME/mulelens-fin06.git
git branch -M main
git push -u origin main
```
Never paste GitHub passwords or personal access tokens into chat or source files. GitHub will provide an authentication flow in your browser. Verify the files appear on the repository page.

---

## Part G — Deploy (only after local success)

Deployment is optional and can take longer than the hackathon allows. Do not spend the final hour debugging cloud hosting at the expense of a working local demo.

### 19. Deploy API on Render

1. Push the repo to GitHub first.
2. Create/sign into Render at `https://render.com/` and choose **New → Blueprint** (or Web Service).
3. Connect the GitHub repository and select its `render.yaml`.
4. Let Render build the Docker service. Inspect deploy logs; wait for **Live**.
5. Open `https://YOUR-RENDER-SERVICE.onrender.com/api/health`. It must return status `ok`.
6. Record the URL; it is not secret. Cold starts on free tiers may be slow.

If Blueprint fails, use **New Web Service → Docker**, select the repo and deploy. Check that `Dockerfile` is at the repository root. A successful backend is not sufficient unless the frontend can reach it.

### 20. Deploy frontend on Vercel

1. Sign in at `https://vercel.com/` using GitHub.
2. **Add New → Project**, import the repository.
3. Set **Root Directory** to `frontend`.
4. Framework preset: Vite. Build command `npm run build`; output directory `dist`.
5. Add environment variable `VITE_API_URL` with the backend origin, e.g. `https://YOUR-RENDER-SERVICE.onrender.com` (no trailing `/api`). Set `VITE_USE_MOCKS=false`, `VITE_USE_STATIC=false` if the app expects them.
6. Deploy. Open the Vercel URL and test Overview, Network, Evaluation, SIMULATION badge, and browser Console.

Important: the committed Vercel rewrite may need adjustment because Vercel environment-variable rewrites are not always expanded as expected in static Vite output. If frontend requests fail, use the absolute `VITE_API_URL` fetch configuration in the client and redeploy. Check the browser Network tab for CORS errors. Backend CORS is permissive in this demo; this is not a production configuration.

### 21. Test the public URLs from a separate browser

Use a private/incognito window or phone, not your logged-in developer session. Confirm:
- frontend loads;
- API health responds;
- pages do not show a blank state;
- Network lens controls respond;
- no browser console errors;
- API and frontend both clearly describe a synthetic simulation.

If the service is sleeping, wait and refresh once. If broken, remove the public URL from the submission rather than claiming it works.

---

## Part H — Final submission packet

### 22. Review the exact files

At minimum, make sure these are present and open correctly:
- `README.md`
- `submission/slides.pptx` (exactly 7 slides)
- `submission/DEMO_SCRIPT.md`
- `submission/JUDGE_QA.md`
- `submission/SUBMISSION_CHECKLIST.md`
- `submission/screenshots/` (only if genuine screenshots exist)
- `mulelens-submission.zip` (if packaging succeeds)
- GitHub URL and deployed URLs (only if verified)

### 23. Final 2-minute demo checklist

1. Start both local services before the call; open the app at full screen.
2. Keep a backup screen recording or screenshots ready if connectivity fails.
3. Explain the problem briefly; use Bank A lens, then switch to Federated.
4. Describe only what the running UI actually shows. Do not promise unavailable account drawers or case workflows.
5. State clearly that names, accounts and transactions are synthetic.
6. Describe a risk flag as a prompt for a human analyst, never proof or an automatic account freeze.
7. State limitations accurately: simple heuristic prototype, narrow planted patterns, shared-salt HMAC limitation, no validated real-world performance.
8. Avoid claiming national-program integration, regulatory approval, production privacy, a trained ML model, or benchmark superiority.

### 24. Submit on the official portal

Use the official HackDay 2.0 submission form and select/type challenge **FIN06** exactly. Paste the GitHub URL and only a verified live URL. Attach the 7-slide deck if requested. Check required fields, team names, permissions (public repo accessible), and deadline in the official WhatsApp channel. Save the confirmation page/email.

---

## Stop/go checklist

Do **not** call it final until all boxes that you claim are true:
- [ ] Python tests pass from a clean environment.
- [ ] Frontend `npm run build` succeeds.
- [ ] API health and key routes work.
- [ ] The screen shows the persistent synthetic-only badge.
- [ ] Evaluation baseline contains no fabricated constants.
- [ ] Deck is exactly 7 slides and has no unverified numbers.
- [ ] README, demo script, judge Q&A and checklist are reviewed.
- [ ] GitHub push is visible to a logged-out browser.
- [ ] Public deployment URLs are independently tested—or omitted.
- [ ] Known limitations are disclosed in the presentation and submission.
