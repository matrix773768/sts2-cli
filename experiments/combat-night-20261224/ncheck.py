"""Independent engine event capture and replay of already resolved cases, not new games."""
from nengine import *
def echo(tag,source,build):
    import hunter
    folder=T/'echo'/tag
    b,force,cv,h,old=hunter.cp()
    prepare(folder,build,'adjudicate CP steps');boot(folder)
    live=lab.live;engine=live.nv.LAB
    proof=engine.act_proof
    # Exact currently configured proof client, including the production transport.
    exe=Path(proof.exe)
    keys=list(hunter.cases())+['P','W','N']
    records={};log=folder/'events.log'
    print(proof.__class__,exe,getattr(proof,'mode',None),flush=True)
    assert proof.proc is None
    os.environ['STS2_COMBAT_LOG']='1'
    head=0
    with log.open('xb') as out:
        prior=proof.err;proof.err=out
        for line in keys:
            a=read(T/f'hunter/{source}/{line}.gz')
            req=[dict(seed=b['seed'],native_tape=b['prefix']+a['world']['tape'])]
            x,=proof.check(req)
            assert x==a['proof']['trace']
            out.flush();stop=log.stat().st_size
            records[line]=dict(sha=sig(x),span=[head,stop])
            print(line,stop-head,flush=True)
            head=stop
        proof.err=prior
    put(folder/'done.json',dict(rows=records,exe=str(exe),digest=fh(exe),source=source,log=fh(log)))
def run(task,*args):
    if task=='reprice':
        import price_gate
        return price_gate.execute(*args)
    {'echo':echo}[task](*args)
