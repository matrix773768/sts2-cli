"""Check any extra menu slots against time-matched additional scenarios before choosing the single version."""
from proposals8 import *
from plan8 import CELLS
def selection(n):
    order=cohort('dev',192)
    records=[]
    for c in CELLS:
        seen=set()
        for j,(i,u)in sorted(enumerate(order[c]),key=lambda x:sha(raw(['wider-dev',c,x[0]]))):
            if i in seen:continue
            seen.add(i);records.append([c,j,i,u])
            if len(seen)==n:break
    return sorted(records,key=lambda v:sha(raw(['wide-arm',v])))
def rotation(tag,label,prior,method,n):
    design=get('study/'+prior+'/study.json')
    assert design['tag']==tag and design['binary']==digest(binary(tag))and design['access']=='DEV'
    a=design['arms'];baseline=a['U'];select=a[method]
    assert select['event']in (3,5,7)and dict(select,event=4)==a['R']
    broad=dict(focused=True,width=12,samples=8,beam=9,effort=160)
    chosen=dict(broad,propose=28,penalty=100.)
    arms={'U':baseline|chosen,'E':select|chosen,'D':a['D']|chosen|dict(samples=6),
          'F':select|broad,'R':a['R']|chosen,'B':baseline,'O':select,'P':None}
    test(label,tag,n,arms,subset=selection(n))
if __name__=='__main__':rotation(*sys.argv[1:5],int(sys.argv[5]))
