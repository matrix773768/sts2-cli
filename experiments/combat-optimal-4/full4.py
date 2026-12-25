"""Frozen reports, primary and independent endpoints, all receipts and replay gates."""
from gate4 import *
from identity4 import info
from live4 import online
from mid4 import mid
from diagnose4 import decisions,casefile
from paired4 import summary
from survey4 import snapshot,natural
import io
def same(name,x):
    buf=io.StringIO(newline='')
    if x:
        w=csv.DictWriter(buf,list(x[0]),lineterminator='\n');w.writeheader();w.writerows(x)
    else:
        assert name=='UNRESOLVED';buf.write('i,a,arm,master,index,lo,hi\n')
    assert buf.getvalue().encode()==(D/(name+'.csv')).read_bytes(),name
def evidence():
    gate(ids())
    z=info();lab=Lab();draws=Counter()
    for a in ['holdout','challenge']:
        rows=read(K/f'check/{a}.gz')
        c=Counter()
        for x in rows['rows']:
            v=lab(seed=x['n'],init=True,actions=x['tape']);assert sha(raw(v))==x['digest']
            g,l,h=replay(x['n'],v,c);assert rid(g)==x['k']and x['loss']==l
        assert c==Counter(rows['total'])
        draws.update(c)
    lab.close()
    early=list((K/'early').glob('*.json'));assert len(early)==8
    for f in early:
        r=read(f);target=read(curve(r['i'],r['a'])/f"d{r['t']:02}.json")
        assert r['parent']==sha(raw(target))and hashfile(K/r['graph_file'])==r['graph_hash']
        assert r['v']=={k:v[:2]for k,v in target['v'].items()}and F(0)<gap(target)<=F(1,10)
    assert read(K/'check/first-action.json')['sets']==24 and read(K/'check/negative.json')['graph']==4
    for f in sorted((K/'low-final').glob('*/*.json')):
        y=read(f);p=read(K/'review'/f.parent.name/f.name)
        assert y['parent']==p['parent'] and y['v']=={k:v[0]for k,v in p['v'].items()}
    same0=read(K/'double/7-23/d17.json');previous=K/'review/7-23/d17.json'
    assert same0['prior']==hashfile(previous)
    assert all(same0[k]==read(previous)[k]for k in ['v','parent','t'])
    z.update(random=draws,early=len(early),parallel_recheck=hashfile(K/'double/7-23/d17.json'))
    return z
def compare():
    from pilotdata4 import exhibits
    for table_group in [exhibits(),snapshot(),dict(NATURAL=natural()),online(),summary(),decisions(),dict(MID=mid(),TURN=casefile()),alltables()]:
        for name,rows in table_group.items():same(name,rows)
    import light4
    light4.check()
def finish():
    st=tick();receipt=evidence()
    assert not list(K.rglob('*.partial'))
    fs=['global','retry','review','cert','forced','gap','paired','cold','online','live-audit','live-rest','policy','check','early','double','low-final']
    roots={k:sha(raw(source(K/k)))for k in fs}
    print('replayed',now(),flush=True)
    if 'close'in sys.argv:put(K/'confirmed.json',dict(at=now(),evidence=receipt,receipts=roots))
    compare()
    if 'close'in sys.argv:put(K/'review-final.json',dict(at=now(),confirmed=hashfile(K/'confirmed.json'),light={p.name:hashfile(p)for p in sorted(D.glob('*.csv'))},duration=elapsed(st)))
    print('verified',receipt,elapsed(st),now(),flush=True)
if __name__=='__main__':finish()
