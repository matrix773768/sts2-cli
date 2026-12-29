"""Reproducibility on old DEV, randomized hidden-state, disable the generic bridge."""
from lab9 import *
def anchor():
    import math8
    rows=get('dev/survey.json')
    assert rows['assets']==math8.inputs()
    assert [rows['config'][k] for k in ('mode','por','depth','groups','fuel')]==[40,3,7,4,58000]
    summary=[]
    with closing(math8.E58()) as h:
        for r in rows['rows']:
            if r['gate'] or r['cell'] not in CELLS[:2]:continue
            y=get(f"dev/old/{r['cell']}-{r['j']}.gz")['old'];z=orjson.loads(orjson.dumps(h.quote(sample(r['pos']))))
            assert all(y[k]==z[k] for k in ['tape','law','paid','settled','death']),[k for k in ['tape','law','paid','settled','death'] if y[k]!=z[k]]
            assert all(0<p<=n for p,n in z['law'])
            assert not z['off'] and y['quotes']
            n=0
            for a,b in zip(y['quotes'],z['quotes'],strict=True):
                assert all(a[k]==b[k] for k in ('j','quote','word','state','path','fee','m'))
                for k in ('F','L','M'):assert a['report'][k]==b['report'][k]
                assert not a['sampled'] and a['m']==len(a['report']['M'])==len(a['report']['F'])
                assert a['quote']==a['report']['F'][a['j']][-1]
                for j,q in enumerate(a['report']['M']):
                    assert q[0]==j and len(q)==65
                    stopped=[sum(q[k+d] for k in (10,19,28,37)) for d in range(9)]
                    assert min(stopped)>=0 and abs(sum(stopped)-10**12)<=10000
                    for d in range(1,9):assert abs(sum(stopped[:d])+q[1+d]-10**12)<=10000
                n+=a['m']
            summary.append(dict(cell=r['cell'],index=r['j'],moves=len(y['tape']),quotes=len(y['quotes']),candidates=n))
    info('anchor',len(summary),sum(r['candidates']for r in summary))
    return summary
def clean(s):
    return {k:v for k,v in s.items() if k!='work'}|dict(work={k:v for k,v in s['work'].items()if not k.endswith('_ns')})
def run(tag,group):
    checks=[]
    with closing(Tree(tag))as h:
        for r in get('dev/survey.json')['rows']:
            k=f"{r['cell']}-{r['j']}";q=sample(r['pos']);x=get(f'dev/{group}/{k}.gz')
            if 'gap'in x:info(k,x['gap']);continue
            m=sum(y['s']['work']['g'] for y in x['rows'] if y['s'])
            if r['j']>=4 and m:continue
            y=h.ask(**q,closed=True)
            if m:assert y.get('gap','').startswith('disabled/'),(k,m,y.get('gap'))
            else:assert x['tape']==y['tape'] and x['paid']==y['paid']
            z=h.ask(**q,audit_salt=791+17*r['j'],inspect=True)
            assert x['tape']==z['tape'] and x['paid']==z['paid'] and x['hp']==z['hp'],k
            for a,b in zip(x['rows'],z['rows'],strict=True):
                if a['s']:assert clean(a['s'])==clean(b['s']),k
            v=h.ask(**q,ledger=x['tape'])
            assert v['keys']==[a['k']for a in x['rows']] and sum(v['fees'])==x['paid'] and v['hp']==x['hp']
            checks.append(dict(id=k,g=m,deny=y.get('gap','ok'),n=len(x['tape']),search=sha(raw([a['s']['prices'] for a in x['rows'] if a['s']]))))
    info('hidden, disable',len(checks),Counter(x['deny']=='ok'for x in checks))
    save(f'dev/{tag}-tests.json',dict(checks=checks,anchor=anchor()))
if __name__=='__main__':run(*sys.argv[1:])
