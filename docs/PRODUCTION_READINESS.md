# Production readiness: not yet suitable for real financial data

MuleLens is an educational synthetic-data prototype. The redesigned UI and hardened dependency versions do not make its detector or privacy controls production-ready. Do not connect customer accounts, transaction feeds, or production credentials to this application.

## Current prototype boundaries

- Data is generated and fictional (Bank A–F); scores are heuristic signals, not validated fraud probabilities.
- Evaluation uses a synthetic fixture. It is not independent real-world validation, calibration, or a model performance claim.
- Shared-salt HMAC is linkable pseudonymous tokenization—not anonymization, PSI, or secure aggregation.
- Review/audit data is held in process memory and is lost on restart; it is not durable or append-only.
- The app has no production identity/access-control model, tenant isolation, data-retention workflow, incident response plan, or financial-grade security review.

## Minimum work before any controlled real-data pilot

1. **Sponsor and lawful purpose:** obtain a financial institution sponsor, data-controller approval, legal/privacy review, DPIA where applicable, documented lawful basis, data-sharing agreements, retention schedule, and incident responsibilities.
2. **Threat model and security design:** engage an independent security team; design authentication, MFA, role/attribute access control, tenant isolation, key management, secrets rotation, encryption in transit/at rest, network segmentation, abuse controls, and audit requirements.
3. **Privacy architecture:** replace the shared demo salt with a reviewed design. Consider secure aggregation/PSI only after cryptographic protocol review; document leakage, collusion, inference, and re-identification risks. Minimize fields and retention.
4. **Data engineering:** build institution-approved ingestion, schema validation, provenance, deduplication, time handling, quality monitoring, replay controls, and synthetic-to-real environment separation. Never send raw account identifiers across institutions.
5. **Detection validation:** define labels and operational outcomes with investigators; use time- and entity-separated evaluation; measure precision/recall and alert burden on representative holdouts; test drift, calibration, subgroup impact, robustness, and uncertainty. Have independent reviewers reproduce results.
6. **Human decisions:** design investigator workflows, evidence provenance, contestability, escalation, training, override tracking, and prohibitions on automated adverse action. A score must not determine an account restriction by itself.
7. **Operational resilience:** replace in-memory audit with tamper-evident durable storage; introduce backups, recovery tests, observability, incident response, vulnerability management, dependency scanning, change control, load testing, SLOs, and disaster recovery.
8. **Independent go/no-go:** complete penetration testing, privacy review, model-risk review, legal sign-off, user acceptance, and a limited monitored pilot with explicit rollback criteria. Do not represent a pilot result as general effectiveness.

## Presently verified

- Frontend `npm run build` succeeds.
- `npm audit --audit-level=moderate` reports zero vulnerabilities for the current lockfile.
- Backend test suite passes (13 tests; one upstream Starlette/httpx deprecation warning).

These are software checks only, not a production security assessment or authorization to process real financial data.
