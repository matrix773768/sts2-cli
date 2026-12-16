"""Verify exact N join against the previous compact export, original receipt and sealed payload."""
from rp_batch8 import *
JOIN=DES/'normal.json.gz'

def replay_old(item):
    t,v=item
    u=find(t['id'])
    cfg=t['prior']
    assert v['t']==cfg and cfg['hp']=='full' and cfg['moves']==t['moves'] and cfg['n']==t['n']
    raw,rr=[SEVENTH/f.relative_to(JOB) for f in locations(cfg)]
    rec=prior(rr)
    assert sha(rr)==v['receipt'] and rec['payload']==pin(raw) and sha(raw)==v['payload']
    assert rec['config']==v['config'] and rec['t']==cfg
    expect=dict(t=cfg,input=sig(u),strategy=backend()[1],protocol=PROTOCOL,
        backend=sha(SEVENTH/'stage7b/backend.json'),domain=cfg['group']+'/'+u['id'],
        constructs=[sig(endpoint(u,x)) for x in cfg['moves']])
    assert sig(expect)==v['config'] and expect['domain']==t['tag']
    rows=[]
    for (j,k),r,o in zip(itertools.product(range(len(t['moves'])),range(t['n'])),rec['rows'],v['rows'],strict=True):
        q,a=request(u,t,j,k,'N')
        assert r['key']==str(q['key']) and r['actor']==a and (j,k)==(r['a'],r['k'])
        assert r['start']==u['start']['max'] and r['end']==r['start']-r['net']
        assert r['won']==int(r['end']>0) and r['proof'] and r['counts']
        for key in o:
            if key!='cpu':
                assert o[key]==r[key]
        rows.append(dict(o,h='N',proof=r['proof'],trace=r['trace'],entry=r['entry']))
    return dict(task=sig(t),t=t,normal=dict(config=v['config'],receipt=v['receipt'],payload=v['payload']),N=rows)

if __name__=='__main__':
    gate(600000000)
    p=fast(PACK)
    ob=fast(OLD_OB)
    assert sha(OLD_OB)==p['obs7']
    lookup={sig(r['t']):r for name,obs in ob.items() for r in obs}
    todo=[(t,lookup[sig(t['prior'])]) for g in ['dev','train'] for t in p['units'][g]]
    start=time.time()
    with ProcessPoolExecutor(int(sys.argv[1])) as ex:
        rows=[]
        for i,v in enumerate(ex.map(replay_old,todo,chunksize=12),1):
            rows.append(v)
            if i%500==0:
                print(i,round(time.time()-start,2),flush=True)
    print(len(rows),sum(len(r['N']) for r in rows))
    print(put5(JOIN,dict(pack=pin(PACK),prior=pin(SEVENTH/'closed.json'),rows=rows)))
