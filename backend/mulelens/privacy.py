"""Prototype shared-salt HMAC tokenization and aggregate edge payloads.

This reduces direct identifier exposure in the synthetic demo; it is not PSI,
secure aggregation, anonymization, or a production privacy guarantee.
"""
from collections import defaultdict
import hashlib
import hmac


def tokenize(account_id: str, daily_salt: bytes) -> str:
    """Return a truncated prototype HMAC token."""
    return "tok_" + hmac.new(daily_salt, account_id.encode(), hashlib.sha256).hexdigest()[:16]


def federated_payload(transactions: list[dict], salt: bytes = b"demo-only-salt") -> list[dict]:
    """Aggregate tokenized directed edges; omit raw IDs, exact timestamps and amounts."""
    aggregated: dict[tuple[str, str], dict] = {}
    for tx in transactions:
        src = tokenize(tx["src"], salt)
        dst = tokenize(tx["dst"], salt)
        if src == dst:
            continue
        key = (src, dst)
        row = aggregated.setdefault(key, {"src_token": src, "dst_token": dst, "count": 0, "amount_bucket_total": 0})
        row["count"] += 1
        row["amount_bucket_total"] += int(tx["amount"] // 10000)
    return sorted(aggregated.values(), key=lambda row: (row["src_token"], row["dst_token"]))
