from ctx5 import *
from oracle5m import node,test_known,stock,deals,discard
import valid3
class Port(live3.X):
    def __init__(self):
        Engine5.__init__(self,'solo')
        self.large=Unit('w')
def reachable(a):
    seen=set();queue=[dp.change(stock(a),3,1)]
    while queue:
        b=queue.pop()
        if b in seen:continue
        seen.add(b)
        for h,r in deals(a,b):
            queue.append(r)
            if h[7]:
                assert sum(r)>0
                for j,n in enumerate(r):
                    if n:queue.append(dp.change(r,j,-1))
    return dict(a=a,bags=len(seen),sizes=sorted(set(map(sum,seen))),empty_with_shrug=0)
def hands(p,u):
    dev=domain('dev')[164:196]
    found={}
    def save(k,inp,path):
        if k in found:return
        v=valid3.witness(p,u,inp,path)
        found[k]=v
        print(k,v['mask'],path,v['hp'],[t['paid']for t in v['log']],v['counts'])
    for s in dev:
        inp=req(s,0,3)
        for mode in ('death','hit'):
            if mode in found:continue
            f,=p(**inp);g=live3.assemble(f);path=[]
            for turn in range(7):
                if 'board'not in f:break
                def menu():return {live3.encode(g,a):v for a,v in check.menu(g,f).items()}
                if mode=='death':
                    if turn==6:
                        if f['board']['hp']==3 and 14 in menu():save(mode,inp,path+[14])
                        break
                    if turn in (1,2,3):
                        if 5 not in menu():break
                        f,=p(actions=[menu()[5]]);path.append(5)
                    code=6
                else:
                    if 14 in menu() and f['board']['hp']>3:
                        z=valid3.witness(p,u,inp,path,False)['log'][-1]['next']if path else live3.pack(g,g.init)
                        o=node(12,z);m=o['masks']
                        if '1'in m and m['1']['K']['blood'] and z[1][7]==0:
                            save(mode,inp,path+[live3.WORDS.index(k)for k in m['1']['K']['path']]);break
                    while 'board'in f and (3 in menu()or 1 in menu()):
                        a=3 if 3 in menu()else 1
                        f,=p(actions=[menu()[a]]);path.append(a)
                    if 'board'not in f:break
                    code=6
                f,=p(actions=[menu()[code]]);path.append(code)
        if 'hit'in found and 'death'in found:break
    assert 'death'in found
    z=found['death']['log'][-1];assert z['hp']==z['paid']==3 and z['next']is None
    from timed5m import query
    found['death']['guards']=[query(u,dict(st=z['z'],hp=3,mask=12),a)['path']for a in (10,12,13,14,15)]
    assert all(14 not in x for x in found['death']['guards'])
    # Public unit prefixes from an old legal tape, not new scored roots.
    for j,at,label in [(1,15,'empty_end'),(4,13,'joint_cost'),(4,17,'fork')]:
        y=read(Z4/f'pairs/{j}.gz')
        save(label,y['inp'],[e['code']for e in y['runs']['C1']['row']['edges'][:at]])
    z=found['empty_end']['log'][-1]
    assert z['action']==6 and not sum(z['z'][2])and sum(z['next'][1])==5
    for k,v in found.items():
        if k=='death':continue
        if k=='hit':z=next(t['z']for t in v['log']if t['action']==14)
        else:z=v['log'][{'empty_end':12,'joint_cost':7,'fork':13}[k]]['z']
        v['state']=z;v['local']=test_known(u,v['mask'],z)
    put5('native.gz',found)
def constructed(p,u):
    rows=[]
    for a,c in [(4,1),(12,3)]:
        for seed in domain('dev')[164:196]:
            inp=req(seed,0,c);f,=p(**inp);g=live3.assemble(f)
            opts={live3.encode(g,k):k for k in check.menu(g,f)}
            if 13 in opts and (a==4 or 14 in opts):break
        else:raise ValueError(a)
        # Counterfactual discard boundary. Move the undealt stock to discard.
        # This checks the wide engine, never represented as a native draw.
        s=list(g.init);s[2]=s[1]&~(255<<(8*g.slots.index(3)));s[1]=0;s=tuple(s)
        v=valid3.diff(u,g,s,64,opts[13]);st=live3.pack(g,s)
        ans=test_known(u,a,st)
        rows.append(dict(inp=inp,mask=a,diff=v,st=st,ans=ans,closure=reachable(a)))
        print(a,v,rows[-1]['closure'])
    put5('synthetic.gz',rows)
if __name__=='__main__':
    p=Probe('g3');u=Port()
    try:
        if not (Z5/'native.gz').exists():hands(p,u)
        constructed(p,u)
    finally:u.close();p.close()
