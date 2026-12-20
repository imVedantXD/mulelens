import json

import pytest
from fastapi.testclient import TestClient

from mulelens.api import accounts, app, byid, labels, scores, transactions
from mulelens.data_gen import generate
from mulelens.patterns import detect_funnel_candidates
from mulelens.privacy import federated_payload
from mulelens.scoring import score_accounts

client = TestClient(app)


def test_generator_is_deterministic_and_six_fictional_banks():
    a1, t1, l1 = generate(42)
    a2, t2, l2 = generate(42)
    assert (a1, t1, l1) == (a2, t2, l2)
    assert {a["bank"] for a in a1} == {f"Bank {x}" for x in "ABCDEF"}
    assert len(a1) == 240


def test_scoring_does_not_accept_or_depend_on_labels():
    a, t, labels_a = generate(42)
    before = score_accounts(a, t)
    labels_a.reverse()
    assert before == score_accounts(a, t)
    assert len(score_accounts.__annotations__) >= 2


def test_federated_payload_aggregates_and_has_no_raw_identifiers_or_exact_values():
    a, t, _ = generate(42)
    raw_ids = {row["id"] for row in a}
    payload = federated_payload(t[:100], salt=b"test-salt")
    serialized = json.dumps(payload)
    assert not any(raw_id in serialized for raw_id in raw_ids)
    assert all(set(row) == {"src_token", "dst_token", "count", "amount_bucket_total"} for row in payload)
    assert all(row["src_token"].startswith("tok_") and row["dst_token"].startswith("tok_") for row in payload)


def test_federated_graph_never_returns_raw_ids():
    response = client.get("/api/graph?lens=federated")
    assert response.status_code == 200
    body = response.json()
    serialized = json.dumps(body)
    assert not any(account["id"] in serialized for account in accounts)
    assert all(node["id"].startswith("tok_") for node in body["nodes"])
    assert all("first_ts" not in edge and "last_ts" not in edge for edge in body["edges"])


def test_all_federated_and_candidate_routes_tokenize_member_ids():
    for path in ("/api/privacy/compare", "/api/rings", "/api/rings/candidate_01"):
        response = client.get(path)
        assert response.status_code == 200
        serialized = json.dumps(response.json())
        assert not any(account["id"] in serialized for account in accounts)


def test_candidate_detector_uses_only_accounts_and_transactions():
    a, t, labels_a = generate(42)
    expected = detect_funnel_candidates(a, t)
    labels_a[:] = [{"id": "fabricated", "label": 0, "ring_id": "wrong", "pattern": "wrong"}]
    assert expected == detect_funnel_candidates(a, t)
    assert len(expected) == 2
    assert all(len(row["collectors"]) == 3 for row in expected)


def test_degree_baseline_is_recomputed_without_labels_in_ranking():
    threshold = 40
    response = client.get(f"/api/eval?threshold={threshold}").json()
    baseline = response["baselines"][1]
    truth = {row["id"] for row in labels if row["label"] == 1}
    predicted = {i for i, result in scores.items() if result["risk"] >= threshold}
    degree = {i: 0 for i in byid}
    for tx in transactions:
        degree[tx["src"]] += 1
        degree[tx["dst"]] += 1
    chosen = set(sorted(degree, key=lambda i: (-degree[i], i))[:len(predicted)])
    tp, fp, fn = len(chosen & truth), len(chosen - truth), len(truth - chosen)
    tn = len(byid) - tp - fp - fn
    assert baseline["precision"] == round(tp / (tp + fp) if tp + fp else 0, 3)
    assert baseline["recall"] == round(tp / (tp + fn) if tp + fn else 0, 3)
    assert baseline["fpr"] == round(fp / (fp + tn) if fp + tn else 0, 3)


def test_eval_has_no_fabricated_latency_or_old_ring_metric_fields():
    body = client.get("/api/eval?threshold=40").json()
    assert "latency_ms" not in body
    assert "ring_recall" not in body
    assert "segment_fpr" not in body
    assert body["fixture"]["synthetic_only"] is True
    assert "no trained model" in body["provenance"]["scorer"]
    assert 0 <= body["metrics"]["pr_auc"] <= 1


@pytest.mark.parametrize("threshold", [-1, 101])
def test_eval_rejects_out_of_range_threshold(threshold):
    assert client.get(f"/api/eval?threshold={threshold}").status_code == 422


def test_review_validates_account_and_decision():
    assert client.post("/api/review", json={"account_id": "missing", "decision": "confirm", "note": "test note"}).status_code == 404
    assert client.post("/api/review", json={"account_id": accounts[0]["id"], "decision": "bad", "note": "test note"}).status_code == 422
    response = client.post("/api/review", json={"account_id": accounts[0]["id"], "decision": "confirm", "note": "synthetic test"})
    assert response.status_code == 200
    assert "lost on restart" in response.json()["storage"]


def test_smoke_endpoints_and_unknown_lens():
    for path in ("/api/health", "/api/summary", "/api/graph?lens=bank:A", "/api/graph?lens=federated", "/api/accounts", "/api/rings", "/api/privacy/compare", "/api/audit"):
        assert client.get(path).status_code == 200
    assert client.get("/api/graph?lens=bank:Z").status_code == 422
    assert client.get("/api/accounts/unknown").status_code == 404


def test_frontend_is_served_from_same_origin_when_build_exists():
    from pathlib import Path
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if not dist.is_dir():
        pytest.skip("frontend dist is created by the Docker build stage")
    response = client.get("/")
    assert response.status_code == 200
    assert b'<div id="root"></div>' in response.content
