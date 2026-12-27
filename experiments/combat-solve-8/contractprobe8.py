
"""Protocol self-check. Does not select, price, print or replay an individual holdout."""
from cohort8 import *
def validate(tag,scan,arm):
    c=contract(tag,scan,arm)
    assert c['audit']['denominator']==8192
    pub=list(pack(scan));seen=set()
    for r in pub:
        assert r['key']not in seen;seen.add(r['key'])
    n=Counter(v['room']for v in pub if v['held'])
    assert n['Normal']>=184 and n['Weak']>=72
    assert all(not r['prior'] for r in pub if r['held'])
    anchor=read(Z/'schedule/early.json')['rows'][0]['rank']
    assert any(r['rank']==anchor and not r['held']for r in pub)
    print(len(c['code']),len(c['input_sha']),len(seen),n,timestamp())
if __name__=='__main__':validate(*sys.argv[1:])
