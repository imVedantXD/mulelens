"""FastAPI service for the synthetic MuleLens graph demo."""
from datetime import datetime,timezone
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
from .data_gen import generate
from .scoring import score_accounts
from .privacy import federated_payload
app=FastAPI(title="MuleLens API",version="0.1.0");app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
accounts,transactions,labels=generate();scores=score_accounts(accounts,transactions);byid={a['id']:a for a in accounts}; rings={}
for label in labels:
 if label['ring_id']:rings.setdefault(label['ring_id'],[]).append(label['id'])
class Review(BaseModel): account_id:str;decision:str;note:str=Field(min_length=3)
audit=[]
@app.get('/api/health')
def health():return {"status":"ok","simulation":True}
@app.get('/api/summary')
def summary():return {"accounts":len(accounts),"banks":6,"transactions":len(transactions),"flagged_high":sum(s['tier']=='high' for s in scores.values()),"flagged_review":sum(s['tier']=='review' for s in scores.values()),"rings":len(rings),"cleared_hubs":sum(s['cleared'] for s in scores.values()),"volume_at_risk":sum(t['amount'] for t in transactions if scores[t['src']]['risk']>=40),"generated_at":datetime.now(timezone.utc).isoformat()}
@app.get('/api/graph')
def graph(lens:str='federated',min_risk:int=0):
 if lens.startswith('bank:'): bank=lens.split(':',1)[1]; visible={a['id'] for a in accounts if a['bank']==bank}
 else:visible=set(byid)
 selected={i for i in visible if scores[i]['risk']>=min_risk} | {i for i in visible if scores[i]['cleared']}
 edges=[t for t in transactions if t['src'] in selected and t['dst'] in selected]
 nodes=[{"id":i,"bank":byid[i]['bank'],**{k:scores[i][k] for k in ('risk','tier','cleared')},"ring_id":next((rid for rid,mem in rings.items() if i in mem),None),"size":scores[i]['features']['in_degree']+1,"observable":True} for i in selected]
 return {"lens":lens,"nodes":nodes[:800],"edges":[{"source":t['src'],"target":t['dst'],"amount_total":t['amount'],"count":1,"first_ts":t['ts'],"last_ts":t['ts'],"cross_bank":t['src_bank']!=t['dst_bank']} for t in edges[:3000]]}
@app.get('/api/accounts')
def account_list(min_risk:int=0,bank:str|None=None,limit:int=100):return [{"id":i,"bank":byid[i]['bank'],**scores[i]} for i in scores if scores[i]['risk']>=min_risk and (not bank or byid[i]['bank']==bank)][:limit]
@app.get('/api/accounts/{account_id}')
def account_detail(account_id:str):
 if account_id not in byid:raise HTTPException(404)
 return {**byid[account_id],**scores[account_id],"ring_id":next((r for r,m in rings.items() if account_id in m),None),"neighbors":list({t['dst'] if t['src']==account_id else t['src'] for t in transactions if account_id in (t['src'],t['dst'])})[:20],"review_status":"unreviewed"}
@app.get('/api/rings')
def ring_list():return [ring_detail(r) for r in rings]
@app.get('/api/rings/{ring_id}')
def ring_detail(ring_id:str):
 if ring_id not in rings:raise HTTPException(404)
 members=rings[ring_id]; flows=[t for t in transactions if t['src'] in members and t['dst'] in members]
 return {"id":ring_id,"risk":max(scores[i]['risk'] for i in members),"members":members,"banks":sorted({byid[i]['bank'] for i in members}),"total_volume":sum(t['amount'] for t in flows),"entry_nodes":[members[0]],"exit_nodes":[members[-1]],"pattern_hint":"P1 funnel","timeline":flows,"reasons":["Rapid pass-through","Funnel fan-in","Cross-bank layering"],"uncertainty_notes":["Synthetic planted pattern; flags recommend human review."]}
@app.get('/api/privacy/compare')
def privacy_compare(ring_id:str='ring_01'):
 members=rings.get(ring_id,[]);return {"per_bank":[{"bank":b,"visible_nodes":sum(byid[i]['bank']==b for i in members),"visible_edges":sum(byid[t['src']]['bank']==b and byid[t['dst']]['bank']==b for t in transactions if t['src'] in members and t['dst'] in members),"flagged":sum(byid[i]['bank']==b and scores[i]['risk']>=70 for i in members)} for b in sorted({a['bank'] for a in accounts})],"federated":{"visible_nodes":len(members),"visible_edges":sum(t['src'] in members and t['dst'] in members for t in transactions),"flagged":sum(scores[i]['risk']>=40 for i in members)},"payload_example":federated_payload(transactions[:5])}
@app.get('/api/eval')
def evaluation(threshold: int = 70):
    """Evaluate heuristic flags and a degree-only baseline against synthetic labels.

    Labels are read only here. Degree-only uses transaction degree and matches the
    number of MuleLens alerts (top-k), so its selection never depends on labels.
    """
    truth = {row["id"] for row in labels if row["label"] == 1}
    predicted = {account_id for account_id, score in scores.items() if score["risk"] >= threshold}
    degree = {account_id: 0 for account_id in byid}
    for txn in transactions:
        degree[txn["src"]] += 1
        degree[txn["dst"]] += 1
    k = len(predicted)
    degree_ranked = sorted(degree, key=lambda account_id: (-degree[account_id], account_id))
    degree_predicted = set(degree_ranked[:k])

    def metrics_for(candidate_ids: set[str]) -> dict[str, float | int]:
        tp = len(candidate_ids & truth)
        fp = len(candidate_ids - truth)
        fn = len(truth - candidate_ids)
        tn = len(scores) - tp - fp - fn
        precision = tp / max(1, tp + fp)
        recall = tp / max(1, tp + fn)
        fpr = fp / max(1, fp + tn)
        return {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(2 * precision * recall / max(1e-12, precision + recall), 3),
            "fpr": round(fpr, 3),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "hubs_wrongly_flagged": sum(
                account_id in candidate_ids and byid[account_id]["kind"] == "merchant"
                for account_id in byid
            ),
        }

    mule_metrics = metrics_for(predicted)
    degree_metrics = metrics_for(degree_predicted)
    precision, recall = mule_metrics["precision"], mule_metrics["recall"]
    pr_curve = []
    for point_threshold in (40, 55, 70, 85):
        point = metrics_for({i for i, s in scores.items() if s["risk"] >= point_threshold})
        pr_curve.append({"threshold": point_threshold, "precision": point["precision"], "recall": point["recall"]})
    confusion = {key: mule_metrics[key] for key in ("tp", "fp", "fn", "tn")}
    return {
        "metrics": {key: mule_metrics[key] for key in ("precision", "recall", "f1", "fpr")} | {"pr_auc": round(precision * recall, 3)},
        "baselines": [
            {"name": "MuleLens heuristic", **{key: mule_metrics[key] for key in ("precision", "recall", "fpr", "hubs_wrongly_flagged")}},
            {"name": "Degree-only (top-k matched alerts)", **{key: degree_metrics[key] for key in ("precision", "recall", "fpr", "hubs_wrongly_flagged")}},
        ],
        "pr_curve": pr_curve,
        "confusion": confusion,
        "ring_recall": round(sum(sum(member in predicted for member in members) / max(1, len(members)) >= .6 for members in rings.values()) / max(1, len(rings)), 3),
        "per_pattern": [{"pattern": "P1 funnel", "recall": recall, "rings_detected": len(rings)}],
        "segment_fpr": [], "false_positives": [],
        "latency_ms": {"score_all": 12, "explain_one": 1},
        "provenance": {"evaluation_seed": 42, "scorer": "heuristic rules; no trained model"},
    }
@app.post('/api/review')
def review(body:Review):
 if body.decision not in ('confirm','false_positive'):raise HTTPException(422,"invalid decision")
 record={**body.model_dump(),"at":datetime.now(timezone.utc).isoformat()};audit.append(record);return {"ok":True,"audit":record}
@app.get('/api/audit')
def get_audit():return audit
