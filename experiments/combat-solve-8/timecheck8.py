"""DEV latency diagnostic only. All inputs are from paid early trials."""
from timed8 import *
def stress(label,tag,arm,scan):
    assert label.startswith('dry')and not (Z/'freeze.json').exists()
    src={t['rank']:t for t in pack(scan)if not t['held']}
    prior=read(Z/'schedule/dry16.json')['rows'];warm=prior[0]
    # Each fixture is identified by a public entry. No baseline speed or
    # outcome is passed to the player or used for quota decisions.
    dones=[t for f in (Z/'scout/t46').glob('part-*')for t in read(f)]
    slow=sorted(dones,key=lambda t:(-t['record']['clock']['wall'],t['key']))[:36]
    rows=[warm]+[src[t['rank']]for t in slow if t['rank']!=warm['rank']]
    assert all(t['key']==src[t['rank']]['key']for t in slow)
    save(f'schedule/{label}.json',dict(scan=scan,rows=rows,dry=tag,arm=arm))
def check(new,old,arm,limit='9999'):
    a,b=[read(Z/f'schedule/{k}.json')for k in (new,old)]
    assert a['rows']==b['rows']
    out=[]
    for j,row in enumerate(a['rows']):
        if j>int(limit):break
        z,w=[read(Z/f'paired/{k}/{j}.gz')['results'][arm]for k in (new,old)]
        for k in ['bills','death','codes','tape','turns','moves','loss','law','paid','hashes','full','off']:
            assert z[k]==w[k],(row['rank'],k)
        def policies(t):return [{k:v for k,v in q.items()if k not in ('ns','laws')}for q in t['quotes']]
        assert policies(z)==policies(w)
        out.append(dict(rank=row['rank'],key=row['key'],n=len(z['tape']),prior=w['clock']['wall'],current=z['clock']['wall'],
            phases=[w['split'],z['split']],choices=sha(raw(policies(z))),prob=sha(raw(z['law'])),profile=[w['profile'],z['profile']]))
    print(new,old,len(out)-1,sum(r['n']for r in out[1:]),sum(r['prior']for r in out[1:])/1e9,sum(r['current']for r in out[1:])/1e9,max((r['prior']-r['current'],r['rank'])for r in out[1:]))
    save(f'study/{new}-{old}.gz',out)
if __name__=='__main__':
    mode,*args=sys.argv[1:]
    if mode=='stress':
        stress(*args)
        run(args[0])
    elif mode=='same':check(*args)
    else:raise ValueError(mode)
