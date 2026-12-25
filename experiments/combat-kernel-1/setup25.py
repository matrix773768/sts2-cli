from common25 import *
def begin():
    disk=ensure(12e9)
    assert not (K/'open.json').exists()
    assert not subprocess.call(['git','-C',str(R),'merge-base','--is-ancestor',BASE,'HEAD'])
    assert not git('diff',BASE,'--name-only','--','experiments/combat-night-20261224','engine','configs','experiments/combat-por-3','experiments/combat-por-1-night')
    rec=read(R/'experiments/storage-4/receipt.json');closed=read(W/'storage-4/closed.json')
    assert closed['status']=='CLOSED'and rec['seal']==fh(W/'storage-4/closed.json')
    for v in ['cold.json','end.json','reconciled.json']:assert fh(W/'storage-4'/v)==closed['pins'][v]
    pre=nf.runtime('n12')
    pool,rows=panel();dev=split(rows,8,salt='Kpilot25')
    banned={r['world_key']for r in dev}
    keep=split(rows,256,banned,salt='Khold25')
    assert all(r['world_key']not in banned for r in keep)
    source=set(r['world_key']for r in dev+keep)
    for m in source:
        typ,i,seed,file,digest,size=pool[m]
        p=U/file if typ=='od1-fresh' else eng.DEEP/'runs/supplyfight'/file
        assert p.is_file()and p.stat().st_size==size
    fixed={}
    for p in (T/'fixed').iterdir():
        if p.is_dir():fixed[p.name]={q:fh(p/q)for q in ('spec.json','verified.json','done.gz','matrix.gz') if (p/q).exists()}
    spec=dict(at=now(),base=BASE,head=git('rev-parse','HEAD'),status=git('status','-sb'),disk=disk,
       asset=str(A),storage={k:fh(W/'storage-4'/k)for k in ('closed.json','reconciled.json')},
       runtime=pre,topology=pohost.topology(),power=subprocess.check_output(['powercfg','/getactivescheme']).decode('gbk','replace'),
       pool=fh(B/'verified.json'),fixed=fixed,donors=len(source),
       pilots=emit(K/'pilot.gz',dev),hold=emit(K/'hold.gz',keep),reps=3,seed=251225,
       controls=['P','N2816m28'],switches={'R':1,'C':2,'RC':3},contract='FULL all battles / matched cut / separate off-clock private replay',
       gate='same outputs and lower aggregate paired pilot CPU; prefer 2048 then 512 then 128 if bytes + verification + 6GB reserve fit; 70GB minimum',
       cost='ordered reverse pairs. single process affinity 0xff. held fights 11 workers first 6 mask 0xff. 5000 donor cluster draws. no results cached')
    emit(K/'open.json',spec)
    print(spec['disk'],len(dev),len(keep),len(source),pre['exe'])
if __name__=='__main__':begin()
