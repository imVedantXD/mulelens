# MuleLens — FIN06
A synthetic-data-only graph demo for cross-bank mule-network detection. MuleLens explores how opaque, privacy-preserving risk signals can make multi-institution patterns visible while separating suspicious patterns from legitimate high-volume hubs. All outputs are risk flags that recommend human review, never proof or enforcement.

## Architecture
```mermaid
flowchart LR
 A[Seeded synthetic generator] --> B[Behavioral feature/rule scoring]
 A --> C[Evaluation-only labels]
 B --> D[FastAPI graph + review API]
 D --> E[React Lens Switch]
 B --> F[HMAC token edge aggregation]
```

Six fictional banks are represented. Seeded activity includes legitimate settlement hubs and two planted cross-bank funnels. Prototype HMAC tokens use a shared demo salt and are not production privacy; production should use PSI or secure aggregation. The small demo generator and heuristic risk scoring are intentionally limited; there is no trained model in this build. Evaluation uses generated ground truth only in the evaluation route; scoring accepts no labels. Metrics are synthetic, not predictive of real-world outcomes.

## Run locally
1. `make setup`
2. `make serve` (backend)
3. `make web` (frontend at Vite URL)

`make test` runs backend checks. Review flags with a qualified analyst; false positives can cause harm. Provide an appeal/correction path and never automate adverse action from this prototype. See `docs/DECISIONS.md` and `docs/PROGRESS.md`.
