"""Every forecast and every endpoint precedes evaluation. Batch IDs are deterministic."""
from physical import *
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0,str(H))
import check as reference
def batches(pilot,n,k,r,m,u):
    frame=load(W/('pilot-frame.gz' if pilot else 'frame.gz'))
    b=frame['B'];g=frame['G']
    bk=keys('pilotB' if pilot else 'B')
    gk=keys('pilotG' if pilot else 'G')
    bosses=[];roots=[]
    for j,(e,i) in enumerate(assigned(b['pop'],n)):
        bosses.append(dict(b['order'][e][i],id=f'B{j:04d}',idx=j,rank=i,keys=bk[j*k:j*k+k]))
    for i in range(r):
        for st in STAGES:
            j=len(roots)
            roots.append(dict(g['seq'][st][i],id=f'G{j:04d}',keys=[gk[(j*m+l)*u:(j*m+l+1)*u] for l in range(m)]))
    return bosses,roots
def locked(root,folder,func):
    path=W/'plans'/folder/(root['id']+'.gz')
    if path.exists():
        assert root==load(path)['r']
    else:
        plan=func(root)
        save(path,plan)
    return path
def prepare_list(name,unit,worker,roots,m,pilot):
    start=time.perf_counter()
    if unit=='G':
        p=W/'plans'/name/'first.gz'
        if not p.exists():save(p,list(worker.map(first,roots)))
        choices=load(p)
        for q,r in zip(choices,roots,strict=True):assert all(q[k]==v for k,v in r.items())
        switch=time.perf_counter()
        path=p.with_name('supply.gz')
        if not path.exists():save(path,assign_donors(choices,m,pilot))
        dt=time.perf_counter()-switch
        ds=load(path)
        roots=[dict(r,**ds[r['id']]) for r in choices]
        print('donors',len(roots),round(dt,2),sum(d['reuse'] for x in ds.values() for d in x['suffix']),flush=True)
    func=boss_task if unit=='B' else growth_task
    ps=list(worker.map(locked,roots,[name]*len(roots),[func]*len(roots)))
    t=time.perf_counter()-start
    print('plan',unit,len(ps),round(t,2),int(elapsed()),flush=True)
    return ps,t
def pilot(name):
    safe()
    cfg=[16,4,4,3,2]
    b,g=batches(True,*cfg)
    start=time.perf_counter()
    save(W/'plans'/name/'pilot.gz',dict(b=b,g=g,dose=cfg,at=stamp(),native=binaries()))
    result={}
    with ProcessPoolExecutor(2,initializer=boot) as models:
        bp,bt=prepare_list(name,'B',models,b,3,True)
        gp,gt=prepare_list(name,'G',models,g,3,True)
        gen,rev=pools()
        with gen,rev:
            for unit,ps,prep in [('B',bp,bt),('G',gp,gt)]:
                o=part(gen,rev,name+'-'+unit,ps)
                result[unit]=dict(prep=prep,wall=o['wall'],accepted=o['cost']['full'],count=o['assigned'],
                   rate=o['cost']['full']/(prep+o['wall']),total_cpu=o['cost']['cpu']/1e9)
            # Exact replay in reversed cell order, on engineering sources.
            for unit,ps in [('B',bp[:3]),('G',gp[:4])]:
                o=part(gen,rev,name+'-reverse-'+unit,ps[::-1],True)
                compare(o,[name+'-'+unit])
    put(RES/(name+'.json'),dict(result=result,total=time.perf_counter()-start,at=stamp(),dose=cfg))
    print(result,stamp(),flush=True)
def compare(o,source):
    by={tuple(z['id']):z for name in source for z in load(W/'work'/name/'verified.gz')['rows']}
    for v in o['rows']:
        z=by[tuple(v['id'])]
        assert z['ok'] and v['ok'] and all(v[a]==z[a] for a in ['fingerprint','retrace','actions']),v['id']
if __name__=='__main__':supervise(pilot)
