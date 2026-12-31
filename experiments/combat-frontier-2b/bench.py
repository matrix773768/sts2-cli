"""Frozen setup -> entire battle -> teardown, alternating executables at each ordered HP pair."""
from resume import *
from complete import validate
import trial,types
EXEC=types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=A))
NAMES=[('duo2','D21,M21'),('grid3','A21,D21,D10,D20,B21')]
def perf():
    src=validate()
    d=W/'bench'
    d.mkdir(exist_ok=True)
    table=[]
    for j,a in enumerate(src['new']):
        for i,hp in enumerate(src['hp']):
            order=(j+i)%2
            for ix,(exe,arms)in enumerate(NAMES[::-1]if order else NAMES):
                if now()>=HAND:return
                p=d/f'{exe}-{a}-{i}.csv'
                raw=EXEC(exe,'bench',8,a,24,13,16,arms,p,hp)
                b=read(p.with_suffix('.run'));k=arms.split(',')
                data=list(csv.reader(raw.splitlines()))
                assert len(data)==len(k)*16
                seen={}
                for pos,(op,method,x,y,it,*r)in enumerate(data):
                    q=int(it)
                    assert op=='PERF'and hp==x+'.'+y and q==pos//len(k)
                    assert method==(k if q%2==0 else k[::-1])[pos%len(k)]
                    row=dict(zip('first play ns cpu code paid turns segments memo work'.split(),map(int,r),strict=True))
                    stable=tuple(r[4:])
                    assert seen.setdefault((q//2,method),stable)==stable and row['first']<=row['play']<=row['ns']
                    table.append(dict(a=a,hp=hp,exe=exe,arm=method,round=q,first_exe=int(ix==0),peak=b['peak'],**row))
        print(j,a,now(),len(table),flush=True)
    save(W/'bench.csv',table)
    total=[]
    q=rows(OLD/'SEA-CELLS.csv')
    for a in src['new']+[-1]:
        for exe,modes in NAMES:
            for mode in modes.split(','):
                r=[v for v in table if v['exe']==exe and v['arm']==mode and a in(-1,v['a'])]
                h=[v for v in q if v['engine']==exe and v['arm']==mode and a in (-1,int(v['a']))]
                assert len(r)==len(h)*12*16
                y=[float(x['R'])for x in h];extra=[float(x['extra'])for x in h]
                stats=dict(a=a,exe=exe,arm=mode,n=len(r),R=mean(y),max_R=max(y),dR=mean(extra),max_dR=max(extra),
                           peak=max(x['peak']for x in r),ms=sum(x['ns']for x in r)/1.e6,
                           **{u:mean(x[u]for x in r)/1.e6 for u in ['first','play','ns','cpu']},
                           **{f'order{k}':mean(x['ns']for x in r if x['first_exe']==k)/1.e6 for k in (0,1)},
                           **{u:mean(x[u]for x in r)for u in ['paid','turns','segments','work','memo']})
                if (exe,mode)==('duo2','D21'):base=stats
                stats['speed']=base['ms']/stats['ms'];stats['cpu_speed']=base['cpu']/stats['cpu']
                total.append(stats)
                if a==-1:print(exe,mode,*(round(stats[k],5)for k in ('R','dR','max_dR','ns','cpu','order0','order1','speed','cpu_speed')))
    save(DOC/'TIME.csv',total)
def lock():
    stamp('LOCK-TIME',dict(mode='Resume unchanged LOCK-SEA compression claim. D21 duo2 vs A21 grid3. 21 x 12 x 8 x two directions. Include all planned diagnostic arms in each executable. Alternate which executable runs first at each HP pair and each deck. Cold sizes exclude boot of process, include all game-specific setup through destruction. Total game wall primary. Group -1 pooled.',order=NAMES),[OLD/'LOCK-SEA.json',P/'trial.py',P/'pair_score.rs',OLD/'SEA-CELLS.csv',A/'seapunk/plan.json',A/'duo2.exe',A/'grid3.exe'])
if __name__=='__main__':
    if not (DOC/'LOCK-TIME.json').exists():lock()
    perf()
