"""Regression checks on sealed pilot fixtures, unrelated to the confirmation slate."""
from rp_scan1 import *
from copy import deepcopy
from train1 import labels
from audit1 import recalc
from scratch_ce1 import verify_locked
def main():
    safe(True);gc.disable()
    tests=[];report=dict(passed=tests,runtime=verify_locked())
    def reject(why,fn,*args):
        try:fn(*args)
        except AssertionError:tests.append(why)
        else:raise AssertionError(why)
    assert window(5,3,4)==list('B--YY') and window(0,1,2)==[] and window(2,3,3)==list('B-')
    assert window(3,1,3)==list('--Y') and window(1,3,5)==['Y'] and window(4,2,4)==list('---Y')
    assert window(1,2,4)==['-'] and window(5,3,5)==list('B---Y')
    m=np.array([[1,k,2,2,20,9,i] for k,i in enumerate([1,0,0,2,2])]);v=np.array([17.,19.,6.,8.,9.])
    a=labels(m,v);assert a[0]==1 and np.isnan(a[1:3]).all() and abs(a[3]-11)<1e-10 and a[-1]==11
    m[:,5]=50;v[2:]*=2
    b=labels(m,v);assert b[0]==a[0] and b[3]!=a[3] and b[-1]==-30
    m[1,0]=2;reject('cross battle',labels,m,v)
    tests+=['zero C','early death','never fired','delayed restore','single suffix','bootstrap terminal mutation','healing']
    v=load(read(Z/'pilot/checked.json')['readout'])
    assert len({r['enc'] for r in v})==6
    p=next(r for r in v if any(a['channel']=='barrier' for a in r['actions']))
    x=load(p['packet']);tr=x['trace'];ctrl=x['policy']
    k=next(z for z in ctrl['records'] if z.get('channel')=='barrier')
    assert k['action'] in k['q']['prefix']
    assert not tags('StrikeIronclad') and not tags('DefendIronclad') and tags('DramaticEntrance')==['id/DramaticEntrance']
    assert len(tags('Offering'))>=2
    t=dict(entry=next(e for e in range(50000) if wait(e)==1 and draw(e,0,'activate')<.15))
    q=dict(turn=1,ce1=0,original=[0],full=[[0],[1]],prefix=[],paths=[[],[[0,'Uppercut',0,'Attack']]],
           rank=[0,1],play=[],exits=[False,False])
    result=[]
    for cost in [-100.,0.,1.,35.,1000.]:
        u=Policy(t);assert u.respond(q,[0,-cost])==1;result.append(u.log())
    assert all(r==result[0] for r in result)
    u=Policy(t);assert u.respond(dict(q,full=[[0],[1],[1]],paths=q['paths']+[q['paths'][1]],exits=[False]*3),[0,-35,-35])==1
    assert u.records[0]['p']==result[0]['records'][0]['p']
    assert candidates(dict(q,paths=[q['paths'][1]]*2))[0]=={}
    assert not candidates(dict(q,full=[[0],[0,1]]))[0]
    assert not candidates(dict(q,paths=[[],None]))[0]
    assert not candidates(dict(q,full=[],paths=[],exits=[]))[0]
    q1=dict(q,full=[[0]],prefix=[[1]],exits=[False]);u=Policy(t)
    assert u.respond(q1,None)==1 and u.changes[-1]['channel']=='barrier'
    assert u.respond(dict(q1,ce1=1),None)==-1
    tests+=['35HP and negative gaps','duplicate tag','same mechanism','uncommitted tail','unbound','empty','barrier only','once per turn','id and basic exclusions']
    changed=deepcopy(x);i=k['step']
    changed['trace']['rows'][-1]['hand']=[['SENTINEL']]
    changed['answer']['world']['settled'][0]['hp']=-1234
    assert gate(changed,tr)==gate(x,tr)
    changed=deepcopy(x);changed['answer']['world']['tape'][i]=-999
    reject('illegal action',gate,changed,tr)
    z=deepcopy(tr['root']);syn=next(r for r in v if r['source']!='natural')
    item=load(syn['packet']);z=deepcopy(item['trace']['root']);task=item['task']
    z['entry']['instances'][0]=z['entry']['instances'][1]
    reject('duplicate UID',checkroot,task,z)
    reject('prefix boundary',checkroot,dict(task,where=task['floor']),item['trace']['root'])
    reject('wrong resource',checkroot,dict(task,max=task['max']+1),item['trace']['root'])
    old=CD/'two/worlds/76080b2fefeca631d28b.json.gz'
    h=obj(CD/'inventory.json.gz')[old.relative_to(CD).as_posix()];assert h==[old.stat().st_size,sha(old)]
    case=obj(old);a=case['answer']
    errs=[(q['step'],z) for q in a['info']['b_receipts'] for z in q['samples'] if not z['verified']]
    assert [i for i,r in errs]==[26,26,27,27] and all(r['failure']=='ConditionalPublicMismatch' and r['rejected_public_fields']==['top'] for i,r in errs)
    assert case['status']!='FULL'
    def decide(z):
        assert all(v['verified'] for t in z['info']['b_receipts'] for v in t['samples'])
        assert z['certified'] and z['world']['status']=='Death' and z['proof']['hp']==0
    reject('unresolved as death',decide,a)
    tests+=['future perturbation','known top quarantine']
    report.update(top=pin(old),pilot=pin(Z/'pilot/checked.json'),unscored=p['unit'])
    setup1(False)
    assert rt.slot.is_relative_to(Z)
    cross=[]
    for room in TIERS:
        r=next(r for r in v if r['room']==room and r['explore'] and not r['actions'] and r['tries'] and '-' in r['mask'])
        before=load(r['packet']);actual=perform(before['task'],True)
        assert actual['status']=='FULL' and actual['trace']==before['trace']
        rt.arena.equivalent(before['answer'],actual['answer'])
        assert actual['policy']==None and r['C']>r['mask'].count('Y')
        cross.append(dict(original=r['packet'],repeat=stable(Z/'pilot'/('off-'+room+'.json.gz'),actual),mask=r['mask']))
    tests.append('no trigger vs reference binary')
    report['untouched']=cross
    print(tests,flush=True);emit('tests.json',report)
if __name__=='__main__':main()
