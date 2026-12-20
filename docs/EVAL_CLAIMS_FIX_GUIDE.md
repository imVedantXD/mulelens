# Fix the evaluation baseline and claims (Windows / PowerShell)

## Before starting
Open the project folder in VS Code (File → Open Folder → select `mulelens`). In Explorer, expand `backend`, `mulelens`, and `tests`. The workspace contains updated candidate files at:
- `backend/mulelens/api.py`
- `backend/tests/test_core.py`
- `frontend/src/main.tsx`

If you use these candidates, download/copy them over the files in your Windows checkout. Keep backups by copying old files to `.bak` first. The Python test file checks the degree-only numbers by recomputing them, and checks that raw IDs do not appear in the endpoint's token sample.

## 1. Replace the fabricated degree baseline

The old API returns invented constants for Degree-only. In VS Code open `backend/mulelens/api.py`. Replace the complete `/api/eval` handler with the updated handler in the candidate file. It computes transaction degree, chooses the same top-k number of alerts as MuleLens (using degree and a deterministic account-ID tie-break), then computes confusion counts and precision/recall/FPR from labels in the evaluation handler only. The candidate also removes the false training-seed claim from provenance.

Why top-k matching: degree baseline is label-blind when it chooses accounts; ground-truth labels are read only afterward to score it. This makes the comparison reproducible at each threshold. The count is matched to MuleLens alerts, not tuned to maximize the baseline's result.

## 2. Replace tests and verify the baseline

Replace `backend/tests/test_core.py` with the updated candidate. From PowerShell in project root:

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m pytest -q
```

If no `.venv` exists, first create one using Python 3.11 from project root. Do not run Bash-style `PYTHONPATH=.` commands in PowerShell. The pytest config supplies the local package path.

Expected: all tests pass. If `TestClient` complains about httpx, run `python -m pip install httpx` in the activated environment and rerun.

For a manual JSON check while backend server runs:
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/eval?threshold=70" | ConvertTo-Json -Depth 8
```
Confirm there are two rows with names `MuleLens heuristic` and `Degree-only (top-k matched alerts)`, and neither row contains implausible hardcoded constants. Re-run this after restarting backend; values should be deterministic for the same generated data and threshold.

## 3. Remove unsupported ML provenance from UI/docs

The candidate `frontend/src/main.tsx` changes the honesty note to say this is heuristic scoring, not a trained model. Search the repository (VS Code Ctrl+Shift+F) for `train_seed`, `trained on seed 11`, and `trained model`. Remove claims that a model was trained on seed 11. Keep this statement instead: “Heuristic scoring evaluated against synthetic labels; no trained model.” The evaluation response should report `evaluation_seed: 42` and `scorer: heuristic rules; no trained model` only.

## 4. Important remaining label-leak issue (do not skip)

The current `api.py` initializes the `rings` dictionary from `labels` at module startup. That means labels are used outside the evaluation handler for ring display. This violates the strict “labels only in evaluation” condition even though the risk scorer itself never receives labels. Therefore, until ring construction is refactored to use graph behavior / generator metadata that is not the evaluation label table, **do not claim the no-label-leak requirement is fully satisfied**. The current test verifies scorer independence from label order, but does not prove the whole app avoids label-derived ring metadata. A robust next fix is to alter generator output so ring metadata is a separate non-evaluation scenario manifest, and ensure it is not passed to feature/scoring code; or derive rings from graph topology. Make a test that removes/changes labels and confirms graph/ring responses are unchanged while evaluation changes.

## 5. Audit privacy claim

The endpoint response `payload_example` contains token rows from the helper. The updated test compares all raw synthetic IDs against all values in this actual endpoint field. This is a focused check, not a proof that every federated output or production integration is safe. Shared-salt HMAC is still only a prototype.

## 6. Other claims to correct in README, slides and spoken demo

Search and fix these statements:
- Only funnel pattern (P1) is planted in this compact generator. Do not claim P1–P6 coverage.
- Audit decisions are held in process memory; they disappear on restart. Do not call it durable or append-only JSONL yet.
- Shared-salt HMAC tokens are linkable prototype tokens, not anonymization, PSI or secure aggregation.
- No trained ML model exists. Call the scorer a heuristic rules-based scorer.
- The changed baseline values are only valid after tests pass. Read the current API JSON output to quote metrics; include threshold and mark them synthetic.

## 7. Verify web build and API

With frontend dependencies installed:
```powershell
cd ..\frontend
npm run build
```
With backend running in another terminal:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod "http://127.0.0.1:8000/api/eval?threshold=70" | ConvertTo-Json -Depth 8
```
Do not update the deck with metrics until tests pass and the values are verified. Afterward regenerate/review the deck; the current slide script does not automatically embed API metrics or screenshots.
