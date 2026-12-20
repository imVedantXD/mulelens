"""Label-independent structural candidates for the synthetic graph demo.

This transparent temporal-network heuristic accepts only accounts and transactions.
It is distinct from the account risk scorer and never reads generator labels.
Candidates are investigatory leads, not ground-truth rings or fraud determinations.
"""
from collections import defaultdict
from datetime import datetime


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def detect_funnel_candidates(accounts: list[dict], transactions: list[dict]) -> list[dict]:
    incoming: dict[str, list[dict]] = defaultdict(list)
    outgoing: dict[str, list[dict]] = defaultdict(list)
    for tx in transactions:
        if tx["src"] == tx["dst"]:
            continue
        incoming[tx["dst"]].append(tx)
        outgoing[tx["src"]].append(tx)

    candidates = []
    seen: set[tuple[str, ...]] = set()
    # Look for >=3 collector-to-aggregator transfers clustered before an exit;
    # each collector must have >=3 earlier distinct source accounts. The bounded
    # time windows help avoid treating every high-degree hub as a funnel.
    for aggregator, exits in outgoing.items():
        for exit_tx in exits:
            exit_time = _parse(exit_tx["ts"])
            collector_edges = [
                tx for tx in incoming.get(aggregator, [])
                if 0 < (exit_time - _parse(tx["ts"])).total_seconds() <= 2 * 3600
            ]
            sources_by_collector: dict[str, set[str]] = defaultdict(set)
            for collector_edge in collector_edges:
                collector = collector_edge["src"]
                collect_time = _parse(collector_edge["ts"])
                for source_edge in incoming.get(collector, []):
                    gap = (collect_time - _parse(source_edge["ts"])).total_seconds()
                    if 0 < gap <= 4 * 3600:
                        sources_by_collector[collector].add(source_edge["src"])
            qualified = sorted(c for c, srcs in sources_by_collector.items() if len(srcs) >= 3)
            all_sources = sorted({src for c in qualified for src in sources_by_collector[c]})
            if len(qualified) < 3 or len(all_sources) < 6:
                continue
            members = tuple(sorted(set(all_sources + qualified + [aggregator, exit_tx["dst"]])))
            if members in seen:
                continue
            seen.add(members)
            candidates.append({
                "id": f"candidate_{len(candidates)+1:02d}",
                "members": list(members),
                "sources": all_sources,
                "collectors": qualified,
                "aggregator": aggregator,
                "exits": [exit_tx["dst"]],
                "pattern_hint": "funnel-like temporal structure",
                "confidence_note": "Candidate from transaction topology and timing only; requires analyst review.",
            })
    return candidates
