"""One isolated serial order check on the whole 32-world review original.
No budget changes. No extra denominator. Re-run H through explicit B with cap 1400."""
from repair3 import *
import condition3
def repeat():
    check();t=base();data=get('roster.gz')['data']
    h=t.b.Price()
    try:
        with batch()as svc:
            warm=data['pilot'][2]
            for a in 'PEB':
                if a=='P':condition3.conditional(h,warm,svc[0],0)
                else:assert not fight(svc,warm,0,a,96).get('error')
            totals=[]
            for i,r in enumerate(data['review']):
                ref=merged('review',i,0)['results']
                names='PEBH';a=i%4
                names=names[a:]+names[:a]
                if i//4%2:names=names[::-1]
                out={}
                for arm in names:
                    if arm=='P':z=condition3.conditional(h,r,svc[0],0)
                    else:z=fight(svc,r,0,'B'if arm=='H'else arm,1400 if arm=='H'else 96)
                    assert all(z[s]==ref[arm][s]for s in ('events','tape','moves','drink','loss','settled','death'))
                    out[arm]=z['clock']
                totals.append(out)
                save(f'repeat/{i}.json',dict(order=names,clock=out,entry=r['entry']))
                if i%8==7:print(i)
            for arm in 'PEBH':
                print(arm,sum(q[arm]['wall']for q in totals)/32e6,max(q[arm]['wall']/q['P']['wall']for q in totals))
    finally:h.engine.close()
if __name__=='__main__':repeat()
