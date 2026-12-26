"""Resolve conditional values with the largest remaining effect on
ex ante intervals. Original tables and witnesses are never overwritten."""
from attack5 import *
import math
TAG='deeper33'
def load_rows():
    rows=read(HERE/'plan.gz')['rows']
    table=read(R/'docs/combat-optimal-5/ALL33-PROOF.json')
    return {k['k']:k for k in rows},{v['k']:v for v in table}
def plan():
    rows,table=load_rows()
    jobs=[]
    for label in ['11353','NIBBITS_NORMAL-AttackPotion','18642']:
        t=table[label];items=[]
        for c,(lo,up,path,levels) in t['table'].items():
            if lo==up:continue
            width=Fraction(up)-Fraction(lo)if up!='None'else 30
            visits=sum(x.get(c,0)for x in t['choices'])
            if label=='18642'and visits==0:continue
            start=max(n for n,r in levels if r in ['lower','interval','equal','feasible'])+1
            items.append((float(width*visits),c,start))
        for weight,c,t in sorted(items,reverse=True):
            jobs.append(dict(k=label,card=c,t=t,mass=weight))
    store(f'reach/{TAG}/queue.json',dict(jobs=jobs,at=now(),source=hashfile(R/'docs/combat-optimal-5/ALL33-PROOF.json'),maxnodes=297000000))
    print(len(jobs),jobs[:3],now(),flush=True)
def go(j,n,seconds):
    cfg=read(J/f'reach/{TAG}/queue.json')
    rows,table=load_rows();base.DATA=HERE
    until=time.monotonic()+seconds
    for job in cfg['jobs'][j::n]:
        k=job['k'];card=job['card'];key=k+'-'+card
        dest=J/f'reach/{TAG}/{key}/end.json'
        if dest.exists():continue
        f=base.conditional(rows[k],card);g=Game(f)
        t=job['t'];history=[]
        while t<=13:
            while ram()[1]<9200000000 and left()>6500 and time.monotonic()<until:time.sleep(25)
            if left()<=6500 or time.monotonic()>=until:return
            w=width5(g,t,0)
            if w==0:break
            safe(15e9)
            v=layer(key,f,0,t,TAG,cfg['maxnodes'],'deeper33','ax'+str(w),4420000)
            history.append([t,v['status']])
            if v['status']not in ['feasible','interval','lower']or v['solve']['nodes']>=.72*cfg['maxnodes']:break
            t+=1
        store(dest,dict(history=history,at=now(),card=card,k=k))
def refined():
    base.DATA=HERE;reader.DATA=HERE
    old=reader.bounds
    def intersect(row,k,tag):
        l,h,w,s=old(row,k,tag)
        lo,hi,wp,hist=old(row,k,TAG)
        if hi is not None and (h is None or h>hi):h,w=hi,wp
        assert h is None or max(l,lo)<=h
        return max(l,lo),h,w,s+hist
    reader.bounds=intersect
    rows,table=load_rows()
    pairs=[]
    for v in rows.values():
        a,b=reader.analyze(v,lambda c:'offer'if c in PRIOR else 'arsenal')
        k=v['k'];assert Fraction(b['minimum'])>=Fraction(table[k]['minimum'])
        if table[k]['feasible']!='None':assert Fraction(b['feasible'])<=Fraction(table[k]['feasible'])
        a.update(extra=len(list((J/f'reach/{TAG}').glob(k+'-*/??/result.json'))))
        pairs.append((a,b));print(k,a['lo'],a['up'],a['exact'],a['extra'],now(),flush=True)
    sheet('DEEP33',[a for a,b in pairs]);publish('DEEP33-PROOF.json',[b for a,b in pairs])
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    if sys.argv[1]=='go':go(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':refined()
