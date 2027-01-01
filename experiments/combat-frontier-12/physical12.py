"""An executable-prefix decomposition of demand. Never infer gross payment from net HP."""
from measures12 import *
from law12 import states,valid,pressure
from native12 import Probe
def pay(events):return sum(max(0,e[1]-e[2])for e in events if e[0]=='rep9d_hp')
def cost(forest,target,d):
    hp,block=d
    choices=[]
    for i,b,tape,cards,n,actions in states(forest):
        if not b or b['block']<block or len(cards)>2:continue
        e=b['enemies'][0]
        if e['kind']!=target or not valid(e)or e['hp']>hp:continue
        choices.append([n,tape,i,e['hp'],b['block']])
    return min(choices,default=None)
def raw():
    totals=Counter();saveable=[]
    for z in sorted((W/'pairs/dev').glob('*.gz')):
        v=read(z);r=v['r'];seen=set()
        for world in range(1,9):
            seq=v['z'][world*2:world*2+2]
            if not all(x['arrived']for x in seq):continue
            aa,bb=[x['nodes'][0]['b']for x in seq]
            if not all(b['enemies'] and valid(b['enemies'][0])and b['enemies'][0]['kind']==r['target']for b in [aa,bb]):continue
            a,b=aa['enemies'][0]['hp'],bb['enemies'][0]['hp']
            for guard in (0,5):
                for offset in [0,3,6,9,12,-3,-6]:
                    threshold=max(1,min(a,b)-offset)
                    demands=[(max(0,u-threshold),guard)for u in (a,b)]
                    if demands[0]==demands[1]:continue
                    details=[cost(x['nodes'],r['target'],(u-d,bl))for u,x in zip((a,b),seq)for d,bl in demands]
                    ok=[x is not None for x in details]
                    c='rectangle'if all(ok)else 'flip'if ok[0]!=ok[2] or ok[1]!=ok[3]else None
                    if not c or c in seen:continue
                    seen.add(c)
                    saveable.append(dict(k=r['id'],root=r['root'],key=seq[0]['key'],state=[sig(aa),sig(bb)],
                        pre=r['prefix'],a=r['actions'],contract='Q2 live paid, <=2 deterministic plays',d=demands,proof=details,world=world,result=c))
                    totals[c]+=1
            if len(seen)==2:break
    print(totals,flush=True)
    with closing(Probe())as pr:
        for row in saveable:
            spent=[];u=row['pre']
            for i,act in enumerate(row['a']):
                y=pr(row['k'],u+act,fork=[len(u),row['key']],trace=True)
                assert sig(y['nodes'][0]['b'])==row['state'][i]
                tail=y['trail'][len(u):]
                pre=sum(pay(f['events'])for f in tail[:-1])+pay(tail[-1]['cuts'][0][1])
                spent.append(pre+pay(tail[-1]['events']))
                for sol in row['proof'][i*2:i*2+2]:
                    if sol is None:continue
                    c=pr(row['k'],u+act+sol[1],fork=[len(u),row['key']],trace=True)
                    eligible=c['trail'][len(u+act):]
                    assert sum(pay(x['events'])for x in eligible)==sol[0]
                    z=c['nodes'][0]['b'];assert [z['enemies'][0]['hp'],z['block']]==sol[3:]
            row['paid']=spent
            if row['result']=='rectangle':
                aa,ab,ba,bb=[t[0]for t in row['proof']]
                delta=spent[0]-spent[1]
                assert aa-bb==ba-bb+aa-ba==aa-ab+ab-bb
                row['total']=aa-bb+delta
                row['ref_a']=[aa-ab,ab-bb,delta];row['ref_b']=[ba-bb,aa-ba,delta]
    save(W/'review/physical.gz',saveable)
if __name__=='__main__':raw()
