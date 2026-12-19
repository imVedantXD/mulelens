# Judge Q&A
1. **Synthetic-data circularity?** Yes, planted patterns are easier than real adversaries; results are demonstration-only.
2. **HMAC privacy limitations?** Shared secret enables linkage and is not cryptographic multiparty privacy. Production should use PSI/secure aggregation.
3. **False-positive harm?** Flags recommend human review only; require evidence, appeal, expiry and audit.
4. **Millions of accounts?** This in-memory demo will not scale. Use streaming feature stores, partitioned graph compute and incremental scoring.
5. **How is this different from existing tools?** The demo focuses on a clear cross-bank visibility lens and legitimate-hub safeguards, not a production AML replacement.
6. **Adversarial adaptation?** Delays and amount jitter can evade simple rules; monitor drift and red-team continuously.
7. **Data-sharing barriers?** Consent, legal basis, governance and jurisdictional controls must be solved before deployment.
8. **Why these features?** Pass-through, fan-in/out, cross-bank links, cash-outs and account age give interpretable graph evidence.
9. **Are labels used by scoring?** No; labels are consumed only by the evaluation endpoint.
10. **Why not ML?** This compact prototype uses behavior rules; a model is deferred rather than claiming a poorly validated classifier.
11. **What happens after a flag?** A trained analyst reviews evidence; the demo does not freeze accounts or file reports.
12. **Next step?** Validate with governed, privacy-safe representative data, PSI, analyst feedback and calibrated monitoring.
