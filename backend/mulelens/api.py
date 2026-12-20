"""FastAPI service for the synthetic MuleLens graph prototype.

Scores are heuristic. Generator labels are consulted only inside /api/eval.
Federated graph responses use prototype HMAC tokens and aggregate edges; this
is not production-grade privacy or a secure multiparty computation protocol.
"""
from __future__ import annotations

import math
import os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .data_gen import generate
from .patterns import detect_funnel_candidates
from .privacy import federated_payload, tokenize
from .scoring import score_accounts

app = FastAPI(title="MuleLens Synthetic Prototype API", version="0.2.0")
_origins = [x.strip() for x in os.getenv("MULELENS_CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
)

accounts, transactions, labels = generate()
scores = score_accounts(accounts, transactions)
byid = {account["id"]: account for account in accounts}
# Crucially, runtime candidate discovery uses only topology + timestamps.
# Ground-truth labels are deliberately NOT used to build these candidates.
candidates = detect_funnel_candidates(accounts, transactions)
candidate_by_account: dict[str, list[str]] = defaultdict(list)
for candidate in candidates:
    for member in candidate["members"]:
        candidate_by_account[member].append(candidate["id"])
_HMAC_SALT = os.getenv("MULELENS_HMAC_SALT", "mulelens-demo-salt-not-for-production").encode()


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_id: str = Field(min_length=1, max_length=100)
    decision: str = Field(pattern="^(confirm|false_positive)$")
    note: str = Field(min_length=3, max_length=500)


audit: list[dict[str, Any]] = []  # intentionally in-memory prototype storage


def _token(account_id: str) -> str:
    return tokenize(account_id, _HMAC_SALT)


def _metrics(candidate_ids: set[str], truth: set[str]) -> dict[str, float | int]:
    total = len(accounts)
    tp = len(candidate_ids & truth)
    fp = len(candidate_ids - truth)
    fn = len(truth - candidate_ids)
    tn = total - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": round(precision, 3), "recall": round(recall, 3),
        "f1": round(f1, 3), "fpr": round(fpr, 3),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
    }


def _pr_auc(truth: set[str]) -> float:
    """Trapezoidal area under the empirical precision-recall curve."""
    points = []
    for threshold in range(101, -1, -1):
        predicted = {i for i, result in scores.items() if result["risk"] >= threshold}
        metric = _metrics(predicted, truth)
        points.append((float(metric["recall"]), float(metric["precision"])))
    points.sort(key=lambda point: point[0])
    area = 0.0
    for (r0, p0), (r1, p1) in zip(points, points[1:]):
        area += (r1 - r0) * (p0 + p1) / 2
    return round(area, 3)


@app.get("/api/health")
def health():
    return {"status": "ok", "simulation": True, "scorer": "heuristic", "storage": "in-memory"}


@app.get("/api/summary")
def summary():
    return {
        "accounts": len(accounts), "banks": 6, "transactions": len(transactions),
        "flagged_high": sum(result["tier"] == "high" for result in scores.values()),
        "flagged_review": sum(result["tier"] == "review" for result in scores.values()),
        "candidate_patterns": len(candidates),
        "cleared_hubs": sum(result["cleared"] for result in scores.values()),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "simulation": True,
    }


@app.get("/api/graph")
def graph(lens: str = "federated", min_risk: int = Query(default=0, ge=0, le=100)):
    if lens == "federated":
        visible = set(byid)
    elif lens.startswith("bank:") and lens[5:] in set("ABCDEF"):
        bank = f"Bank {lens[5:]}"
        visible = {a["id"] for a in accounts if a["bank"] == bank}
    else:
        raise HTTPException(422, "lens must be federated or bank:Bank A through bank:Bank F")

    selected = {i for i in visible if scores[i]["risk"] >= min_risk or scores[i]["cleared"]}
    if lens == "federated":
        # Tokenized nodes; pair-aggregated edges; no raw IDs, exact timestamps,
        # transaction IDs, or unbucketed amounts in the federated response.
        node_ids = {i: _token(i) for i in selected}
        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for tx in transactions:
            src, dst = tx["src"], tx["dst"]
            if src not in selected or dst not in selected:
                continue
            key = (node_ids[src], node_ids[dst])
            row = grouped.setdefault(key, {"source": key[0], "target": key[1], "count": 0, "amount_bucket_total": 0, "cross_bank": False})
            row["count"] += 1
            row["amount_bucket_total"] += int(tx["amount"] // 10000)
            row["cross_bank"] = row["cross_bank"] or tx["src_bank"] != tx["dst_bank"]
        nodes = [
            {"id": node_ids[i], "bank": "network", "risk": scores[i]["risk"],
             "tier": scores[i]["tier"], "cleared": scores[i]["cleared"],
             "candidate_patterns": candidate_by_account.get(i, []),
             "size": scores[i]["features"]["in_degree"] + 1,
             "observable": True}
            for i in sorted(selected)
        ]
        edges = sorted(grouped.values(), key=lambda row: (-row["count"], row["source"], row["target"]))
    else:
        # Bank-local view is explicitly a local simulation; only intra-bank edges.
        nodes = [
            {"id": i, "bank": byid[i]["bank"], "risk": scores[i]["risk"],
             "tier": scores[i]["tier"], "cleared": scores[i]["cleared"],
             "candidate_patterns": candidate_by_account.get(i, []),
             "size": scores[i]["features"]["in_degree"] + 1, "observable": True}
            for i in sorted(selected)
        ]
        edges = [
            {"source": tx["src"], "target": tx["dst"], "amount_total": tx["amount"],
             "count": 1, "cross_bank": False}
            for tx in transactions
            if tx["src"] in selected and tx["dst"] in selected
            and byid[tx["src"]]["bank"] == f"Bank {lens[5:]}"
            and byid[tx["dst"]]["bank"] == f"Bank {lens[5:]}"
        ]
    return {"lens": lens, "nodes": nodes[:800], "edges": edges[:3000], "simulation": True}


@app.get("/api/accounts")
def account_list(min_risk: int = Query(default=0, ge=0, le=100), bank: str | None = None, limit: int = Query(default=100, ge=1, le=500)):
    if bank is not None and bank not in {f"Bank {letter}" for letter in "ABCDEF"}:
        raise HTTPException(422, "unknown synthetic bank")
    return [
        {"id": i, "bank": byid[i]["bank"], **scores[i], "candidate_patterns": candidate_by_account.get(i, [])}
        for i in sorted(scores)
        if scores[i]["risk"] >= min_risk and (bank is None or byid[i]["bank"] == bank)
    ][:limit]


@app.get("/api/accounts/{account_id}")
def account_detail(account_id: str):
    if account_id not in byid:
        raise HTTPException(404, "unknown synthetic account")
    return {
        **byid[account_id], **scores[account_id],
        "candidate_patterns": candidate_by_account.get(account_id, []),
        "neighbors": sorted({tx["dst"] if tx["src"] == account_id else tx["src"] for tx in transactions if account_id in (tx["src"], tx["dst"])})[:20],
        "review_status": "unreviewed",
    }


def _candidate_detail(candidate: dict) -> dict:
    member_ids = set(candidate["members"])
    # Return only tokens in the cross-institution candidate detail.
    return {
        "id": candidate["id"], "pattern_hint": candidate["pattern_hint"],
        "member_tokens": [_token(i) for i in candidate["members"]],
        "bank_count": len({byid[i]["bank"] for i in member_ids}),
        "source_count": len(candidate["sources"]), "collector_count": len(candidate["collectors"]),
        "aggregator_token": _token(candidate["aggregator"]),
        "exit_tokens": [_token(i) for i in candidate["exits"]],
        "confidence_note": candidate["confidence_note"],
        "uncertainty_notes": ["Synthetic data; structural candidate only; analyst verification required."],
    }


@app.get("/api/rings")
def ring_list():
    # Backwards-compatible route name; contents are label-independent candidates.
    return [_candidate_detail(candidate) for candidate in candidates]


@app.get("/api/rings/{ring_id}")
def ring_detail(ring_id: str):
    candidate = next((c for c in candidates if c["id"] == ring_id), None)
    if candidate is None:
        raise HTTPException(404, "unknown structural candidate")
    return _candidate_detail(candidate)


@app.get("/api/privacy/compare")
def privacy_compare():
    payload = federated_payload(transactions[:25], salt=_HMAC_SALT)
    return {
        "simulation": True,
        "tokenization": "prototype shared-salt HMAC; not anonymization, PSI, or secure aggregation",
        "per_bank": [{"bank": f"Bank {letter}", "local_accounts": sum(a["bank"] == f"Bank {letter}" for a in accounts)} for letter in "ABCDEF"],
        "federated": {"aggregate_edges_in_example": len(payload), "candidate_patterns": len(candidates)},
        "payload_example": payload,
    }


@app.get("/api/eval")
def evaluation(threshold: int = Query(default=70, ge=0, le=100)):
    """Compare heuristic predictions and degree-only baseline to synthetic truth.

    Labels are read only here; no output from this endpoint should be generalized
    beyond this generated fixture. The detector/scorer never receives labels.
    """
    truth = {row["id"] for row in labels if row["label"] == 1}
    predicted = {i for i, result in scores.items() if result["risk"] >= threshold}
    degree = {i: 0 for i in byid}
    for tx in transactions:
        degree[tx["src"]] += 1
        degree[tx["dst"]] += 1
    degree_predicted = set(sorted(degree, key=lambda i: (-degree[i], i))[:len(predicted)])
    heuristic = _metrics(predicted, truth)
    baseline = _metrics(degree_predicted, truth)
    curve = []
    for point_threshold in (0, 20, 40, 60, 80, 100):
        point = _metrics({i for i, result in scores.items() if result["risk"] >= point_threshold}, truth)
        curve.append({"threshold": point_threshold, "precision": point["precision"], "recall": point["recall"]})
    by_pattern = defaultdict(set)
    for row in labels:
        if row["label"] == 1 and row.get("pattern"):
            by_pattern[row["pattern"]].add(row["id"])
    per_pattern = []
    for pattern, members in sorted(by_pattern.items()):
        per_pattern.append({"pattern": pattern, "positive_accounts": len(members), "recall": round(len(predicted & members) / len(members), 3) if members else 0.0})
    return {
        "threshold": threshold,
        "fixture": {"seed": 42, "accounts": len(accounts), "positive_labels": len(truth), "synthetic_only": True},
        "metrics": {key: heuristic[key] for key in ("precision", "recall", "f1", "fpr")} | {"pr_auc": _pr_auc(truth)},
        "confusion": {key: heuristic[key] for key in ("tp", "fp", "fn", "tn")},
        "baselines": [
            {"name": "MuleLens heuristic", **{key: heuristic[key] for key in ("precision", "recall", "fpr")}},
            {"name": "Degree-only (top-k matched alerts)", **{key: baseline[key] for key in ("precision", "recall", "fpr")}},
        ],
        "pr_curve": curve,
        "per_pattern": per_pattern,
        "provenance": {"evaluation_seed": 42, "scorer": "heuristic rules; no trained model", "warning": "Single synthetic fixture; not real-world validation."},
    }


@app.post("/api/review")
def review(body: Review):
    if body.account_id not in byid:
        raise HTTPException(404, "unknown synthetic account")
    record = {**body.model_dump(), "at": datetime.now(timezone.utc).isoformat(), "simulation": True}
    audit.append(record)
    return {"ok": True, "audit": record, "storage": "in-memory; lost on restart"}


@app.get("/api/audit")
def get_audit():
    return {"records": audit, "storage": "in-memory; lost on restart", "simulation": True}

# In the Render Docker image the built React app is served by this same service.
# Local development still uses Vite (see frontend/vite.config.ts).
_web_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _web_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_web_dist), html=True), name="web")
