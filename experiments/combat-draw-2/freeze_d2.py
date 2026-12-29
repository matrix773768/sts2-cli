"""Post-pilot choices. The single b7 executable supplies all ordinary controls."""
from driver2 import *
from quality_d2 import analyze,summary,PILOT,indices
TAG='e2'
ARM=6415
COST=140
TICKETS=128
HELD={'H':['share','fixed','test','shift','changed'],'M':['test','focus']}
DIAG={'b':(0,'MH',100),'prices':(0,'MH',100),'test':(ARM,'MH',COST),'fixed':(ARM,'H',100),
      'share':(256,'H',100),'shift':(512,'H',100),'changed':(ARM+512,'H',COST),'focus':(8,'M',100)}
MORE={'H':['half','cap','local','half_open','local_shift','half_shift','even','even_shift'],'M':[]}
def evidence():
    verify_sources()
    s=get('self/e26415.json')
    assert all(s['negative'].values())and s['stats']['diff']and s['stats']['cuts']and s['stats']['net']
    for k,h in s['files'].items():assert digest(OUT/f'self/e26415/{k}.gz')==h
    for key in ('p1Weak-0','p2Normal-0'):
        assert all(x['status']=='complete'for x in get('series/'+key+'.gz')['runs'].values())
    rows=analyze('pilot',MORE,96,False);summary(rows)
    export('PILOT_LIMIT.csv',[r for r in rows if r['arm']=='H'])
    for f in ['PILOT_CLOCK','PILOT_MATCH','PILOT_POINTS','PILOT_BASE']:assert (DOC/(f+'.csv')).exists()
    return {f.name:digest(f)for f in DOC.glob('PILOT*')}
def freeze():
    assert not git('diff','--cached','--name-only')
    ev=evidence()
    assert not list((OUT/'base').glob('c*.gz'))
    t=get('sample.json')['roles']
    assert len(t['confirm'])==64 and len(t['pilot'])==32
    keys={k:digest(OUT/k)for k in ('start.json','sample.json','self/e26415.json','bin/e2/pin.json','series/p1Weak-0.gz','series/p2Normal-0.gz')}
    info('freeze',save('freeze.json',dict(at=now(),code=code(),bind=keys,dev=ev,exe=digest(exe(TAG)),base=BIND['exe'],diag=DIAG,
       pricing=TICKETS,full=['b','P','fixed','test'],variant=ARM,cost=COST,
       primary='64 preassigned DEV, 8/cell. All included. b7 vs test. Full survival, HP, joint paid and potion. Donor-paired bootstrap 95%, no claims from nonsignificance. P and fixed charge secondary. No tuning.',
       roots='All b7 openings + first subsequent decision at turn>=2 if available. H test and b7 shifted coordinate post flip rate and paired utility on independent POR12 tickets. M unchanged, targeted opening diagnostic only. Decompose free/terminal/unopened/proxy. Timing serial 24 H and 12 M twice. Target 0.90 to 1.10 H aggregate.',
       basis='35% remaining fuel, max 96 cuts, deterministic largest priority. Restrict transferred update to +/-3 per gap, never transfer evidence. Original full schedule for M. Hold explicit masses. P and trial recoveries forbidden.')))
def lock():
    z=get('freeze.json')
    assert z['variant']==ARM and z['cost']==COST and z['pricing']==TICKETS and z['exe']==digest(exe(TAG))
    assert orjson.loads(orjson.dumps(DIAG))==z['diag']
    for d,m in [(HOME,'code'),(OUT,'bind'),(DOC,'dev')]:
        for k,h in z[m].items():assert digest(d/k)==h,k
    verify_sources()
    return digest(OUT/'freeze.json')
if __name__=='__main__':freeze()
