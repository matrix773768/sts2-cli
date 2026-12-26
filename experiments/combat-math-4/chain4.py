"""Use the frozen battle executor. Initialize the quiet D2 service lazily on a gate change."""
from ctx4 import *
from trial4 import parse,query,show
import compile4,reader3
def chain_src():
    s=compile4.generate('fast')
    assert s.encode()==(Z4/'build/fast/code.rs').read_bytes()
    a='if x[0]!=0{base=Search{program:Program::lower(deck(z.a)),a:z.a,model:2,'
    assert s.count(a)==2
    return s.replace(a,'if base.a!=z.a{base=Search{program:Program::lower(deck(z.a)),a:z.a,model:2,')
class Chain(live3.X):
    def __init__(self,arm):
        Engine4.__init__(self,'chain')
        self.large=Unit('w');self.kind=dict(C1=10,D2=2)[arm]
    def plan(self,z,mask,t,hp,budget,model,reset=False):
        assert t==2 and mask in (4,12)
        v=parse(self.ask(query(z,hp,mask,t,self.kind,budget,int(reset))))
        assert v['path']
        return dict(v,visits=v['nodes'],work=budget,t=t)
CFG=dict(work=2000000,depthR=[2]*4,depthB=[2]*4,model=2)
def controls():
    return [dict(s=s,i=i,cell=k,order=['C1','D2']if j%2==0 else['D2','C1'])
        for j,(s,(i,k))in enumerate(zip(domain('dev')[140:148],[(7,1),(7,1),(7,1),(7,1),(7,3),(7,3),(0,1),(0,1)],strict=True))]
def nominate():
    assert hashfile(Z4/'lock.json')==hashfile(D4/'LOCK.json')
    gen4('chain',chain_src())
    u=Chain('C1')
    try:
        data={r['name']:r for r in read(Z4/'roots.gz')}
        for s in ['955071','P09','P11','P04']:
            r=data[s];a=u.plan(r['st'],4,2,r['hp'],2000000,2,s=='955071')
            v=read(Z4/f'runs/fast/{s}-C1.gz')['pilot']
            assert a['v']==v['v']and a['path']==v['path']
        r=data['955071'];x=u.plan(r['st'],4,2,r['hp'],1,2,True)
        assert x['fallback']and x['path']==read(Z4/'runs/one/955071-D2.gz')['pilot']['path']
        put4('fallback.json',x)
    finally:u.close()
    z=dict(arm='C1',vs='D2',plan=controls(),cfg=CFG,src=src4(),at=now(),lock=hashfile(Z4/'lock.json'),
       roots=hashfile(Z4/'roots.gz'),exe=hashfile(Z4/'build/chain/roll.exe'),rule='8 M2 DEV prefix-independent seeds, no resampling. FULL both. All reveals reprice. No repeat domain.')
    print(put4('chain.json',z));put4(D4/'CHAIN.json',z)
def locked4():
    z=read(Z4/'chain.json')
    assert hashfile(Z4/'chain.json')==hashfile(D4/'CHAIN.json') and z['plan']==controls()
    assert z['exe']==hashfile(Z4/'build/chain/roll.exe')and z['roots']==hashfile(Z4/'roots.gz')
    for p,h in z['src'].items():assert hashfile(H4/p)==h
    return z
def pairs():
    z=locked4();p=Probe('g3');u={a:Chain(a)for a in ('C1','D2')}
    try:
        for j,pt in enumerate(z['plan']):
            dest=f'pairs/{j}.gz'
            if (Z4/dest).exists():continue
            gate();inp=req(pt['s'],pt['i'],pt['cell']);out={}
            for arm in pt['order']:
                out[arm]=live3.play(p,u[arm],inp,CFG)
            put4(dest,dict(pt=pt,inp=inp,runs=out))
            print(j,[(a,v.get('loss'),v.get('dead'),v.get('error','')[-420:])for a,v in out.items()])
            if any('error'in v for v in out.values()):break
    finally:
        for v in u.values():v.close()
        p.close()
if __name__=='__main__':{'nominate':nominate,'play':pairs}[sys.argv[1]]()
