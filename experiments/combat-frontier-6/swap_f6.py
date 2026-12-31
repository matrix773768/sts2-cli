"""Separate replay and tamper audit. No online callbacks."""
from audit_f6 import *
import copy
def paired(observer,b,tape,j,key):
    if j:
        pre=observer(**pv.hdr(b),actions=tape[:j],init=True)
        post=observer(ticket=key,actions=tape[j:],init=True)
        assert all(pre[-1][k]==post[0][k]for k in ('board','detail','deck'))
        return pre+post[1:]
    return observer(**pv.hdr(b),ticket=key,actions=tape,init=True)
def first(z):
    x=z['result'];l=x['world']['search_log'][0]
    return compare.clean([ {k:v for k,v in l.items()if k!='f6'}, {k:v for k,v in l['f6'].items()if not k.endswith('_ns')},
                           compare.group(z).get(l['step'])])
def check(name,where):
    guard(True);setup()
    rows=[]
    with closing(pv.Verify())as p,closing(port.Paired())as h:
        for name0 in ('draw','potion','choice','phase','top','act'):
            ref=get(W/name/(name0+'-None.gz'))
            z0=prove(p,ref)
            record(W/where/(name0+'-native.gz'),z0)
            base=z0['frames']
            j=len(ref['offline']['audit_force'])
            for key in (743219,2983407):
                z=get(W/name/(name0+'-'+str(key)+'.gz'))
                w=z['result']['world'];l=w['search_log'][0];assert j==l['step']
                x,y=first(z),first(ref)
                assert x==y,(name0,compare.delta(x,y))
                assert w['depth']['root'][:2]==[base[j]['board'],base[j]['detail']]
                obs=paired(h,z['b'],w['tape'],j,key)
                assert obs[-1]['settled']==w['settled'][0]['hp']
                metrics=routecheck(z,obs)
                change=[];start=j
                for i in range(j,min(len(obs),len(base))-1):
                    assert obs[i]['detail']==base[i]['detail']
                    assert obs[i+1]['index']==base[i+1]['index']
                    a,b=obs[i+1].get('board'),base[i+1].get('board')
                    if a!=b:
                        start=i+1;change=[k for k in a if a[k]!=b[k]]if a and b else ['terminal']
                        break
                if change:assert start>=j+len(words(l))
                rows.append(dict(test=name0,id=z['case']['id'],j=j,key=key,same=sig(y),
                    commit='.'.join(map(str,words(l))),diverge=start if change else '',fields='+'.join(change)))
                record(W/where/(name0+str(key)+'.gz'),dict(frames=obs,metrics=metrics))
            print(name0,[r['fields']for r in rows[-2:]],flush=True)
            assert any(r['fields']for r in rows[-2:])
        for f in sorted((W/name).glob('w*.gz')):
            z=get(f);record(W/where/f.name,prove(p,z))
    table('SWAPS',rows)
if __name__=='__main__':check(*sys.argv[1:])
