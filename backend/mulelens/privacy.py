"""Prototype tokenization and federated payload construction."""
import hashlib,hmac

def tokenize(account_id: str, daily_salt: bytes) -> str:
    """Return a truncated HMAC token; never include source identifiers in shared rows."""
    return "tok_"+hmac.new(daily_salt,account_id.encode(),hashlib.sha256).hexdigest()[:8]
def federated_payload(transactions: list[dict], salt: bytes=b"demo-only-salt") -> list[dict]:
    """Aggregate edges using opaque tokens and timestamps, omitting raw account IDs."""
    out=[]
    for t in transactions:
        out.append({"src_token":tokenize(t["src"],salt),"dst_token":tokenize(t["dst"],salt),"count":1,"amount_bucket":int(t["amount"]//10000),"first_ts":t["ts"],"last_ts":t["ts"]})
    return out
