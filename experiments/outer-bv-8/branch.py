"""Stratified common-ancestor four-way real suffixes. Forced choice happens once, subsequent menus stay Legacy."""
from bv import *
import draw,harvest,public8 as pub
def planname(phase,i):return U/'branch'/phase/f'{i:05d}.gz'
def plan(phase,blocks,n):
    p=planname(phase,blocks[0])
    if p.exists():
        b=load(p)
        assert b['blocks']==blocks and b['n']==n
        return b
    roots=draw.branch(phase,blocks,n)
    tasks=[];items=[]
    for v in roots:
        s=v['seed'];j=v['step']
        ref=U/phase/f'{s}-L.gz'
        a=load(ref);w=a['world']
        r=next(r for r in pub.candidates(a) if r['step']==j)
        picked=r['action']
        assert w['tape'][j]==picked==r['ov']['base']
        token=next(x['hash'] for x in a['query'] if x['step']==j)
        prefix=sig(w['tape'][:j])
        items.append(dict(v,prefix=prefix,action=picked,query=token,source=digest(ref)))
        for candidate in r['ov']['candidates']:
            ix=candidate['id']
            if ix==picked:continue
            tasks.append([f'branch-{phase}/{ix}',s,'L',[j,ix,token]])
    assert len(tasks)==n*3
    b=dict(n=n,blocks=blocks,phase=phase,roots=items,tasks=tasks,created=stamp())
    save(p,b)
    return b
def branch_path(phase,rec,action):
    s=rec['seed']
    return U/(phase if rec['action']==action else f'branch-{phase}/{action}')/f'{s}-L.gz'
def check(plan):
    phase=plan['phase'];i=plan['blocks'][0]
    d=load(U/'blocks'/('branch-'+phase)/f'{i:05d}.gz')
    assert d['identity']==sig(plan['tasks'])
    hashes={r['path']:r['hash'] for r in d['receipts']}
    results=[]
    for r in plan['roots']:
        s=r['seed'];j=r['step']
        src=load(branch_path(phase,r,r['action']))
        initial=next(x for x in src['world']['rows'] if x['step']==j)
        ends=[]
        for ix in range(4):
            f=branch_path(phase,r,ix)
            a=load(f);w=a['world']
            assert digest(f)==(r['source'] if ix==r['action'] else hashes[f.relative_to(U).as_posix()])
            assert a['verified'] and a['verification']=='FULL' and w['tape'][j]==ix
            assert sig(w['tape'][:j])==r['prefix']
            row=next(x for x in w['rows'] if x['step']==j)
            assert row['ov_pre']==initial['ov_pre'] and row['ov']==initial['ov']
            assert all(row['ov_post'][k]==z for k,z in initial['ov']['candidates'][ix]['projection'].items())
            assert all(m['choice']==m['base'] for m in a['model_requests'] if m['kind']=='card' and m['step']!=j)
            ends.append(dict(file=f.relative_to(U).as_posix(),status=a['status'],signature=a['signature']))
        results.append(dict(root=r,ends=ends))
    out=U/'branch-verified'/phase/f'{i:05d}.gz'
    if not out.exists():save(out,results)
    assert load(out)==results
def batch(phase,plans):
    name='branch-'+phase
    sets=[(p['blocks'][0],[tuple(x) for x in p['tasks']]) for p in plans]
    harvest.batch(name,sets,8)
    for p in plans:check(p)
def main(phase):
    assert phase=='probe'
    with mutex('world'):batch(phase,[plan(phase,[0,32],6)])
if __name__=='__main__':run(main)
