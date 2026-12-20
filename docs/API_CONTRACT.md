# API contract

All routes are under `/api`. The service only serves generated synthetic records.

- `GET /health`: service, simulation, scorer and storage status.
- `GET /summary`: generated counts, risk-tier counts, and number of structural candidate patterns.
- `GET /graph?lens=federated&min_risk=0`: HMAC-token nodes and grouped/bucketed directed edges. No raw account IDs or exact transaction timestamps are returned here.
- `GET /graph?lens=bank:A&min_risk=0`: fictional bank-local simulation graph; local synthetic account IDs may be present.
- `GET /accounts?min_risk=40&limit=100&bank=Bank%20A`: local synthetic review queue.
- `GET /accounts/{account_id}`: synthetic local detail, heuristic reasons, and neighbors.
- `GET /rings`: backwards-compatible route name returning label-independent structural funnel candidates; all member identifiers are tokenized.
- `GET /rings/{candidate_id}`: tokenized summary of one structural candidate.
- `GET /privacy/compare`: tokenization caveat and a tokenized, grouped edge example.
- `GET /eval?threshold=40`: synthetic-only confusion metrics, degree-only top-k baseline, empirical precision-recall curve, and evaluation provenance. Labels are used only in this endpoint.
- `POST /review`: body `{ "account_id": "...", "decision": "confirm|false_positive", "note": "..." }`. Demo-only in-memory entry.
- `GET /audit`: temporary in-process review entries and explicit storage disclaimer.

HMAC is prototype shared-salt tokenization, not anonymization, PSI, secure aggregation, or production-grade privacy. Risk flags recommend human review, never automatic adverse action. Audit entries are lost on restart.
