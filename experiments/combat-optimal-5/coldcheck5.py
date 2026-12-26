"""Offline native replay of primary records. Safe on the closed run:
never open an evidence file for writing, even for delayed-tick receipts."""
from opt import *
import retick5 as ticks
def readonly(name,item):
    assert read(J/name)==item
ticks.store=readonly
def piece(n,j,smoke=False):
    data=read(J/'blind.json')['files']
    frozen=read(J/'native-review.json')['files']
    token=hashfile(J/'confirm.json')
    assert token==hashfile(DOC/'LOCK.json')
    assert hashfile(HOME/'audit5.py')==read(J/'review-plan.json')['reader']
    plan=list(spec.read(DOC/'PLAN.csv'))
    assert len(plan)==7*len(data)==7*len(frozen)==13440
    lab=Lab()
    try:
        for i in ([1919,582,0]if smoke else range(len(data)-1-j,-1,-n)):
            p=J/f'checked/{i:04}.gz'
            assert hashfile(p)==frozen[p.name]
            assert ticks.a.audit(i,lab,data,plan[7*i:7*i+7],token)==read(p),i
    finally:lab.close()
if __name__=='__main__':
    if len(sys.argv)==1:
        piece(1,0,True);print('verified 63 native combats')
    elif len(sys.argv)==3:piece(*map(int,sys.argv[1:]))
    else:
        n=int(sys.argv[1]);assert 1<=n<=10
        t=time.monotonic()
        children=[subprocess.Popen([sys.executable,'-B',__file__,str(n),str(j)])for j in range(n)]
        codes=[p.wait()for p in children]
        assert not any(codes),codes
        print('verified 40320 native combats',round(time.monotonic()-t,1),now())
