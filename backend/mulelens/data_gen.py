"""Generate deterministic synthetic transfer networks for demonstrations."""
from __future__ import annotations
import random
from datetime import datetime, timedelta, timezone

BANKS=[f"Bank {x}" for x in "ABCDEF"]
def generate(seed: int=42, n_accounts: int=240) -> tuple[list[dict],list[dict],list[dict]]:
    """Return accounts, transactions and evaluation-only labels."""
    r=random.Random(seed); accounts=[]
    for i in range(n_accounts):
        accounts.append(dict(id=f"acct_{seed}_{i:04d}",bank=BANKS[i%6],age_days=r.randint(5,2500),kind="customer"))
    # Legitimate high-volume settlement hubs, explicitly benign hard negatives.
    for i in range(8):
        accounts[i].update(kind="merchant",age_days=900+i*30)
    labels=[dict(id=a['id'],label=0,ring_id=None,pattern=None) for a in accounts]
    tx=[]; base=datetime(2026,1,1,tzinfo=timezone.utc)
    def edge(src,dst,amount,minutes):
        if src==dst:return
        ts=base+timedelta(minutes=minutes)
        tx.append(dict(txn_id=f"tx_{len(tx):06d}",ts=ts.isoformat(),src=accounts[src]['id'],dst=accounts[dst]['id'],amount=round(amount,2),channel="transfer",src_bank=accounts[src]['bank'],dst_bank=accounts[dst]['bank']))
    for _ in range(1500):
        src=r.randrange(n_accounts); hub=r.randrange(8) if r.random()<.18 else r.randrange(n_accounts)
        edge(src,hub,r.lognormvariate(7.4,0.8),r.randrange(30*24*60))
    # Two multi-bank funnel rings.
    for ring, start in [("ring_01",40),("ring_02",90)]:
        sources=list(range(start,start+12)); collectors=list(range(start+12,start+15)); agg=start+15; cash=start+16
        for idx,s in enumerate(sources):
            edge(s,collectors[idx%3],r.randint(8000,45000),idx*9)
        for c in collectors: edge(c,agg,r.randint(60000,130000),160+r.randrange(40))
        edge(agg,cash,r.randint(150000,250000),250)
        for i in [*sources,*collectors,agg,cash]: labels[i].update(label=1,ring_id=ring,pattern="P1 funnel")
        accounts[cash]['kind']="cashout"
    return accounts,tx,labels
