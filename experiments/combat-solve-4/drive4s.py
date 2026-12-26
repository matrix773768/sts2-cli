from survey4s import *
from types import SimpleNamespace
from play3s import clock2,cost2
from read_ss import native,full_charge,total_mass
from machine2 import Unit
from drive_ss import Dual
class Engine(U3):
    def __init__(self,tag='final'):
        self.ir=setup('prod')
        path=Z4s/'build'/tag
        binary=path/'service.exe'
        assert hashfile(binary)==read(path/'meta.json')['binary']
        self.p=subprocess.Popen([binary],stdin=-1,stdout=-1)
        self.width=163;self.legacy=False
def same(a,b):
    assert signature_ss(a)==signature_ss(b)
def table_rows():
    auth4()
    assert hashfile(Z4s/'survey.gz')==read(Z4s/'pre.json')['survey']
    return read(Z4s/'survey.gz')
def pick_old(i):
    parent=auth4()[i-1]
    assert parent['part']=='build'
    return parent
def obs(p,u,old,add):
    for seed in domain('diagnostic')[:50]:
        inp=case(seed,7,add)
        f,=p(**inp);g=Extended(f);s=g.init
        assert len(extra(f))==len(add)
        z=combo(f,u.ir)[0]
        assert z==(['joint.effects']if len(add)>3 else []),z
        acts=check.compare(g,s,u,f)
        if not any(g.label(a).split(':')[0]in add for a in acts):continue
        t=time.perf_counter_ns()
        q,m=u.plan(g,s,2);elapsed=time.perf_counter_ns()-t
        qq,mm=old.plan(g,s,1)
        assert m==mm and dict(q,ns=0)==dict(qq,ns=0)
        details=[]
        for a,idx in acts.items():
            x=u.step(g,s,a)
            assert x==old.step(g,s,a)
            nf=p(**inp,actions=[idx])[-1]
            y,c,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf)
            if y is not None:check.compare(g,y,u,nf)
            details.append([a,idx,c,w,d,sha(raw(nf))])
        return dict(add=add,inp=inp,edges=details,gap=z,quote=q,ns=elapsed)
    raise ValueError(add)
def paired(p,u,old):
    tests=[]
    for group in [['MoltenFist']*4,['Anger','MoltenFist','NeowsFury','Stomp']]:
        for n in (3,4):
            d=obs(p,u,old,group[:n]);tests.append(d)
            print(group[0],n,len(d['edges']),d['quote']['edges'],d['ns']/1e6)
    return tests
def pilot():
    sub=[pick_old(i)for i in [5,7,27]]
    x=actual(sub);lab=Host();p=Probe('g3');u=Engine('pilot');old=U3('prod')
    try:
        put4s('pilot/controlled.gz',paired(p,u,old))
        for r in sub:
            k=r['rank'];z=record(lab,u,r,x[r['entry']],1);show(z)
            put4s('pilot/'+k+'.gz',z)
            same(z,read(Z3s/f'run/{k}.gz')['D'])
    finally:p.close();lab.close();u.close();old.close()
if __name__=='__main__':pilot()
