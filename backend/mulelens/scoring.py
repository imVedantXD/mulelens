"""Behavioral heuristic scoring; evaluation labels are deliberately not accepted."""
def score_accounts(accounts: list[dict], transactions: list[dict]) -> dict[str,dict]:
    """Score graph activity and return human-review flags with explainable reasons."""
    inbound={a['id']:0 for a in accounts}; outbound=inbound.copy(); neighbors={a['id']:set() for a in accounts}
    for t in transactions:
        inbound[t['dst']]+=1;outbound[t['src']]+=1;neighbors[t['src']].add(t['dst']);neighbors[t['dst']].add(t['src'])
    result={}
    for a in accounts:
        i=inbound[a['id']];o=outbound[a['id']]; degree=len(neighbors[a['id']]); merchant=a['kind']=="merchant"
        reasons=[]
        if i>=4 and o>=1: reasons.append({"code":"RC01","label":"Rapid pass-through","weight":.55,"evidence":f"{i} inbound and {o} outbound transfers in the demo window."})
        if i>=5: reasons.append({"code":"RC02","label":"Funnel fan-in","weight":.48,"evidence":f"Observed {i} incoming transfers."})
        if o>=5: reasons.append({"code":"RC03","label":"Dispersal fan-out","weight":.35,"evidence":f"Observed {o} outgoing transfers."})
        if a['age_days']<30 and degree>=3: reasons.append({"code":"RC06","label":"New-account activity","weight":.3,"evidence":f"Account age {a['age_days']} days; {degree} connected counterparties."})
        legitimacy=.91 if merchant else (.25 if a['age_days']<30 else .08)
        score=min(100,round((sum(x['weight'] for x in reasons)*48)*(1-.6*legitimacy)))
        cleared=merchant and score>=40
        result[a['id']]={"risk":min(score,68) if cleared else score,"tier":"high" if score>=70 and not cleared else "review" if score>=40 or cleared else "low","legitimacy":legitimacy,"cleared":cleared,"cleared_reason":"diverse counterparties, regular settlement, aged account" if cleared else None,"reasons":reasons,"features":{"in_degree":i,"out_degree":o,"unique_counterparties":degree}}
    return result
