from ctx5 import *
from transfer5m import locked
class K1(chain4.Chain):
    def __init__(self):
        Engine5.__init__(self,'solo')
        self.large=Unit('w');self.kind=14
def nominate():
    locked()
    rows=read(Z5/'new.gz')
    changes=[]
    for r in rows:
        a,b=[read(Z5/('study/'+r['name']+'-'+k+'.gz'))['p']['path']for k in ('C1','K1')]
        if a!=b:changes.append([r['name'],trial4.show(a),trial4.show(b)])
    assert len(changes)==1
    name,a,b=changes[0]
    q=read(Z5/f'bounds/{name}-14.gz')
    saved=(q['options'][a][1]-q['options'][b][2])/q['scale']
    assert saved>0
    plans=[dict(**r,order=['K1','C1']if j%2 else ['C1','K1'])for j,r in enumerate(read(Z5/'open.json')['pairs'])]
    z=dict(at=now(),arm='K1',plan=plans,cfg=chain4.CFG,src=src5(),lock=hashfile(Z5/'lock.json'),new=hashfile(Z5/'new.gz'),
           changes=changes,gain_floor=saved,why='Only K1 recovered the old single-enemy RB fork. Positive new root switch. Smaller cold overhead. 8 fixed FULL pairs, no replacements.')
    print(saved,put5('nominate.json',z));put5(D5/'NOMINATE.json',z)
def verify():
    locked()
    z=read(Z5/'nominate.json')
    assert hashfile(Z5/'nominate.json')==hashfile(D5/'NOMINATE.json') and z['lock']==hashfile(Z5/'lock.json')
    assert z['new']==hashfile(Z5/'new.gz')
    for p,h in z['src'].items(): assert hashfile(H5/p)==h,p
    return z
def play():
    z=verify()
    p=Probe('g3');u={'C1':chain4.Chain('C1'),'K1':K1()}
    try:
        for j,pt in enumerate(z['plan']):
            path=f'pairs/{j}.gz'
            if (Z5/path).exists():continue
            gate()
            inp=req(pt['s'],pt['i'],pt['cell']);runs={}
            for arm in pt['order']:runs[arm]=live3.play(p,u[arm],inp,z['cfg'])
            put5(path,dict(pt=pt,inp=inp,runs=runs))
            print(j,[(a,v.get('loss'),v.get('dead'),v.get('error','')[-460:])for a,v in runs.items()])
            if any('error'in v for v in runs.values()):break
    finally:
        p.close()
        for v in u.values():v.close()
if __name__=='__main__':{'lock':nominate,'play':play}[sys.argv[1]]()
