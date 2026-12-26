"""One new neutral added to D0, compare fixed opening orders after freeze."""
from extra5 import *
import whitepair5 as a,whitestudy5 as w
def config():
    adapt()
    a.WHITE=w.WHITE=sorted(EXTRA+list(WHITE))
    a.Game=w.Game=Model
    a.A0=w.A0=set(a.menu0(a.AP))
    a.C0=w.C0=set(WHITE)
def run(j,n,tag='xw1b'):
    for domain in ('diff','generated/tests'):assert not read(J/f'{domain}/{tag}.json')['bad']
    config()
    for c in EXTRA[j::n]:
        f=w.context(a.SKIP,c)
        tr=[]
        k=w.name(a.SKIP,c)
        end=J/f'reach/nwhite/{k}/end.json'
        if end.exists():continue
        for t in [1,2,3,4,6,8,10,12]:
            while reach5.ram()[1]<7200000000 and left()>3490:time.sleep(5)
            if left()<3490:return
            u=reach5.width5(Model(f),t,0)
            if not u:break
            q=reach5.layer(k,f,0,t,'nwhite',52000000,'nwhite','wxp'+str(u),2650000)
            tr.append((t,q['status']))
            if q['status']not in ('lower','interval','feasible')or q['solve']['nodes']>42000000:break
        store(end,dict(reached=tr,tag=tag,at=now(),src=hashfile(HOME/'neutral5.py')))
if __name__=='__main__':run(*map(int,sys.argv[1:]))
