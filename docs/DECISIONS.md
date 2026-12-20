# Project decisions

- **Prototype scope:** synthetic deterministic graph, fictional Bank A–F, no real customer data.
- **Scoring:** interpretable heuristic only; no trained model claim. Threshold flags are review prompts, not proof or automatic decisions.
- **Candidate patterns:** topology/timing heuristic that accepts accounts + transactions; ground-truth labels are only consumed inside `/api/eval`.
- **Federated illustration:** shared-salt HMAC tokens and grouped/bucketed edges. This mitigates direct identifier exposure in the demo response but is not anonymization, PSI, secure aggregation, or production privacy.
- **Operations:** review audit is in-memory and lost on backend restart. No durable audit promise.
- **Deployment:** Docker backend and Vite frontend deployment configs are included; hosted deployment still requires a human-owned GitHub/Render/Vercel setup and verification.
