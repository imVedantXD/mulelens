# Decisions
- Use a compact deterministic synthetic generator and behavioral heuristic scoring for a reproducible demo; model blend is omitted until robust training/evaluation data are available. No labels enter scoring/features.
- Prototype privacy uses daily HMAC tokens and edge aggregates; it is not production privacy. Recommend PSI/secure aggregation.
- Frontend is a dependency-light React/Vite TypeScript app, prioritizing the Lens Switch and evaluation clarity over broad component-library adoption.
- No deployment credentials or live URLs are available; deployment remains a human action.
