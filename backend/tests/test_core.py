from mulelens.data_gen import generate
from mulelens.privacy import federated_payload
from mulelens.scoring import score_accounts
from mulelens.api import app
from fastapi.testclient import TestClient

def test_privacy_payload_has_no_raw_ids():
    a,t,_=generate(); p=federated_payload(t[:30]); ids={x['id'] for x in a}
    assert all(not (ids & set(row.values())) for row in p)
def test_scoring_independent_of_labels():
    a,t,l=generate(); first=score_accounts(a,t); l.reverse(); assert first==score_accounts(a,t)
def test_endpoints():
    c=TestClient(app); assert c.get('/api/health').status_code==200
    assert len(c.get('/api/graph').json()['nodes'])>0
    assert c.get('/api/eval').json()['provenance']['evaluation_seed'] == 42
    assert c.get('/api/rings').status_code==200
