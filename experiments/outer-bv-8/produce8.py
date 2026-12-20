"""BV8 block coordinator. First index and count are 128-world units for training."""
from bv import *
import active,branch,draw,harvest,rescue8
def pinned():
    safe()
    plan=load(OUT/'protocol.json')
    assert digest(CFG)==plan['parent'] and digest(U/'reservation.json')==plan['registry']
    amendment=load(OUT/'amendment-1.json')
    assert amendment['parent']==digest(OUT/'protocol.json')
    assert amendment['previous']==plan['source']['active.py']
    cap=load(OUT/'amendment-2.json')
    assert cap['parent']==amendment['parent'] and cap['previous']==plan['source']['world.py']
    updated={'active.py':amendment['updated'],'world.py':cap['updated'],'prefix8.py':cap['verifier']}
    for name,h in dict(plan['source'],**updated).items():assert digest(E/name)==h,name
    for ref in [plan['world'],*plan['backend'].values()]:
        assert digest(A/ref['path'])==ref['sha256']
    return plan
def issue(phase,positions,workers=8):
    todo=[(ix,harvest.roots(phase,ix,n)) for ix,n in positions if not (U/'blocks'/phase/f'{ix:05d}.gz').exists()]
    if todo:harvest.batch(phase,todo,workers)
def mixed(phase,starts,units,nbr):
    prepare=[];paths=[]
    for start in starts:
        parts=[start,start+64]
        v=draw.plan(phase,start,parts,units,start//128*units*19)
        prepare.append(v)
        if nbr:paths.append(branch.plan(phase,parts,nbr))
    if paths:branch.batch(phase,paths)
    rescue8.batch(phase,prepare)
def report(phase,starts):
    for start in starts:
        costs={}
        for name in (phase,'branch-'+phase):
            z=[load(p) for ix in (start,start+64) if (p:=U/'blocks'/name/f'{ix:05d}.gz').exists()]
            if z:costs[name]=dict(jobs=sum(v['count'] for v in z),cpu=sum(v['cpu'] for v in z),wall=sum(v['wall'] for v in z))
        packs=[rescue8.evidence(p) for p in (U/'single-blocks'/phase).glob(f'{start:05d}-*.gz')]
        rows=[r for v in packs for r in v['receipts']]
        cfg=load(draw.path_of(phase,start))
        assert len(rows)==len(cfg['tasks']) and {r['task'] for r in rows}=={x['group'] for x in cfg['tasks']}
        costs['single']=dict(jobs=sum(v['count'] for v in rows),cpu=(sum(v['cpu'] for v in rows)+sum(x['cpu'] for v in packs for x in v.get('failed',[])))/1e9,wall=sum(v['wall']+v.get('retry_wall',0) for v in packs),
           bad=sum(not r['passed'] for r in rows),planned=cfg['planned'])
        f=U/'complete'/phase/f'{start:05d}.json'
        if not f.exists():put(f,dict(offset=start,elapsed=elapsed(),free=shutil.disk_usage(U).free,costs=costs))
        print('through',phase,start+128,costs,stamp(),flush=True)
def group(phase,i,n):
    starts=[128*j for j in range(i,i+n)]
    issue(phase,[(j,64) for k in starts for j in [k,k+64]])
    mixed(phase,starts,39,12 if phase=='training' else 0)
    report(phase,starts)
def main(job,*args):
    pinned()
    with mutex('campaign'):
        if job in ('training','dev'):
            first,count=map(int,args)
            group(job,first,count)
        elif job=='diagnostic':
            issue(job,[(0,64),(64,64)])
            branch.batch(job,[branch.plan(job,[0,64],32)])
        elif job=='panel':
            count=int(args[0])
            issue(job,[(j,64) for j in range(0,count,64)])
        else:raise ValueError(job)
if __name__=='__main__':run(main)
