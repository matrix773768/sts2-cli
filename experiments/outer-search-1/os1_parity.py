"""Check actual and internal action paths, rather than comparing just totals."""
from os1_run import *
from os1_policy import act,cards
from collections import Counter


def load(label,seed):
    path=home(label)
    item=read(path/f"{seed}.receipt.json")
    assert item['seed']==seed and item["full"]==item["effective"]==1
    w,=read(open_pin(item['file']))['worlds']
    assert w['full'] and w['resolved'] and w['seed']==seed
    return w


def check():
    statistics=Counter()
    rows=[]
    for seed in range(3250000000,3250000048):
        a,b,c=[load("pilot-"+k,seed) for k in ("raw","identity","skip")]
        for k in ("status","tape","metrics","deck","relics","choices","ending","boss","menus"):
            assert a[k]==b[k],(seed,k)
        for k in ("tapes","counts"):
            assert a['verified'][k]==b['verified'][k]
        assert not b["overrides"]
        statistics.update(legacy=a['metrics']['clear2'],pilot=c['metrics']['clear2'],changed=int(bool(c['overrides'])))
        early=next((r for r in c["decisions"] if r["choice"]!=r["base"]),None)
        if early:
            t=early["step"]
            assert a['tape'][:t]==c['tape'][:t] and a['tape'][t]!=c['tape'][t]
            root=next(m for m in a['menus'] if m['step']==t)
            assert sig(root)==early['root']
            bad=dict(root,mask=root['decision']['base'])
            assert cards(bad) is None
            assert act(bad,{"method":"skip"})[0]==early["base"]
            missing=orjson.loads(orjson.dumps(root))
            missing["decision"]["candidates"][0]["projection"]=None
            assert cards(missing) is None
            statistics.update(rejected=2)
        rows.append([seed,a['status'],len(a['tape']),a['fights'],sum(a['cost'].get(s,0.) for s in
            ('bridge','proof','outer_proof','act_proof','boundary_proof','host')),c['overrides']])
    assert statistics['changed']>40
    fixed(JOB/'parity.json',dict(rows=rows,summary=statistics,fast=min(rows,key=lambda v:v[4]),slow=max(rows,key=lambda v:v[4])))
    print(statistics,min(rows,key=lambda v:v[4]),max(rows,key=lambda v:v[4]),flush=True)


if __name__=="__main__":
    check()
