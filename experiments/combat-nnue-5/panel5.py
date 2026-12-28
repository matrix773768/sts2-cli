"""P/r same-encounter diagnostic, using authorized, previously read DEV only."""
from treeops5 import *
def run(tag,folder,pilot=False):
    import fieldtest2 as fv
    h=fv.base();h.c.OUT=h.b.OUT=OUT;h.c.DOC=h.b.DOC=DOC
    fv.physical.EXTRA=fv.NF
    from source import blocked
    view=h.access.load_dev()
    l=get('lock.json');group=l['full_dev']['keys']
    ranks=[fv.history('dev.gz')['groups']['S'][0]['rank']]+[r['rank']for r in group]
    arms='PrGEMB'
    if pilot:ranks=ranks[:1]
    def log(dest,phase,letters):
        assert dest==folder and letters==arms
        rows=h.get(ranks)
        for r in rows:
            h.access.require_dev(view,r['entry'],r['donor'])
            assert not blocked(r)
        assert h.info(rows[1:])==group[:len(rows)-1]
        save(dest+'/lock.json',dict(rows=h.info(rows),boot=tag,bin=digest(executable(tag)),arms=arms,lock=digest(OUT/'lock.json')))
        return rows
    @contextmanager
    def engines():
        with fv.service(fv.OLD)as g,tree(tag,['a51','b51'])as live:
            yield fv.physical.Many({fv.OLD:g,'active':live})
    def handler(host):
        def evaluate(g,s,u,a,index):
            if a in 'Gr':return fv.physical.pick(host,g,s,u,a,index)
            assert g.x[121]==s[124]==0
            start=time.perf_counter_ns()
            row=dict(code=g.code,state=g.init)
            v=request5(host['active'],row,'vine',[*cfg(*l['arms'][a]),0,0,*s])
            x=fv.decode(v)
            assert not x['sampled']
            return dict(x,path=fv.physical.path(x),ns=time.perf_counter_ns()-start,paid=x['fee'],ix=x['j'],
                   report={k:v[k]for k in ('F','L','M','J2','V')if k in v}),[]
        return evaluate
    h.b.pin=log;h.b.engine=engines;h.b.method=handler
    h.b.paired(folder,'transfer',arms)
if __name__=='__main__':run(*sys.argv[1:])
