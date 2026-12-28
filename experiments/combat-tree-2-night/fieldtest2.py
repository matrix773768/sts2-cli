"""Rotating P / r / G1 / W0 / shared D1 and TREE-2 on PANEL-ACCESS-1 v2."""
from crown import *
import physical
from source import blocked
NAMES={'P':'P','r':'r','G':'G1','M':'W0','A':'D1','C':'C640','E':'Tree','B':'Low','R':'Round','S':'Middle','J':'Guided','L':'Long'}
def context():
    t=base()
    t.c.OUT=t.b.OUT=OUT;t.c.DOC=t.b.DOC=DOC
    physical.EXTRA=NF
    return t
def public_choice(h,grid,g,s,u,a,index):
    if a not in grid:return physical.pick(h,g,s,u,a,index)
    start=now()
    assert g.x[121]==s[124]==0
    v=quote2(h['new'],dict(code=g.code,state=g.init),grid[a],0,s)
    d=decode(v)
    assert not d['sampled']
    return dict(d,path=physical.path(d),ns=now()-start,paid=d['fee'],ix=d['j'],
                report={k:v[k]for k in ('F','L','M','J2','V')if k in v}),[]
@contextmanager
def engines(tag):
    with service(OLD)as old,service(Z/'shareTree')as share,service(tag)as tree:
        yield physical.Many({'new':tree,OLD:old,physical.NARROW:share,physical.FULL:share})
def experiment(folder,tag,cohort,arms,grid,trial=False,receipt=''):
    t=context();warm=history('dev.gz')['groups']['S'][0]['rank']
    ranks=[warm]+[r['rank']for r in cohort]
    assert len(set(ranks))==len(ranks)
    assert not any(r['rank']in {'5786','24978','24986'}for r in cohort)
    def log(name,group,letters):
        assert name==folder and letters==arms
        rows=t.get(ranks)
        assert all(not blocked(r)for r in rows)
        assert [r['rank']for r in rows]==ranks and [t.key(r)for r in rows[1:]]==[r['key']for r in cohort]
        if not trial:
            assert not t.owners().intersection(t.donor(r)for r in rows[1:])
            assert all(r in get('panel.gz')['items']for r in cohort)
        payload=dict(tag=tag,ids=ranks,arms=arms,names=NAMES,grid={k:asdict(c)for k,c in grid.items()},
            sample=t.info(rows),exe=[pin(executable(x))for x in [tag,Z/'shareTree',OLD]],
            users=pin(OUT/'panel.gz'),source=pin(HOME/'fieldtest2.py'),phase=group,receipt=receipt)
        keep(folder+'/lock.json',payload)
        return rows
    t.b.pin=log
    t.b.engine=lambda:engines(tag)
    t.b.method=lambda h:lambda *args:public_choice(h,grid,*args)
    t.b.paired(folder,'pilot'if trial else'transfer',arms)
def heat():
    experiment('park',TAG,rootset(['30210','16578','163','17986','14577']),'PrGMAESR',
               {'E':limb(),'S':limb(58),'R':limb(m=46)},True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
