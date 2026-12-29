"""Audit the first 32 paired two-act worlds on every combat prefix."""
from review9 import *
def outcome(it,x,pr,tag):
    i,a=it;w=x['world']
    seed=registry('natural')[i]['seed']
    assert w['world']==seed and w['status']==x['status']and w['steps']==len(w['tape'])
    full=w['status']in ('Death','Boss2Clear')
    frames=w['ov_fights'];resolved=w['settled'];n=len(resolved)
    assert len(frames)==n or (not full and len(frames)==n+1)
    assert frames
    enc=Counter();tot=Counter();events=0;shallow=[];reason=''
    if a=='P2':
        assert x['i']==i and x['master']==registry('natural')[i]['master']
        assert x['proof']and (not full or x['verified']=='FULL')
        wall=x['ns'];verify=0
    else:
        assert x['tag']==tag and x['cfg']==dict(depth=7,fuel=58000)
        assert len(x['fights'])==len(frames)and full==x['valid']
        if full:
            proof=x['proof'];v=proof['boundary']
            assert proof['actual'] and proof['outside'] and v['steps']==w['steps'] and v['end']==w['ov_end']
            assert v['death']==(w['status']=='Death') and v['milestones']==w['act2_milestones']
        else:reason=x['fights'][-1]['result'].get('gap',w['status'])
        for e in x['event_choices']:
            assert e['mode']=='native_fixed_blind_sweep'
            assert not any(f['step']<=e['step']<f['step']+len(r['actions']) for f,r in zip(frames,resolved))
            events+=1
        wall=x['wall'];verify=x['proof_ns']
    for j,(f,row) in enumerate(zip(frames,resolved)):
        key=str(f['entry']['act'])+f['room']
        enc[key]+=1
        start=f['step'];t=[z[1]for z in row['actions']]
        assert t==w['tape'][start:start+len(t)] and row['enc']==f['enc']
        assert row['entry_step']==start and row['win']==(row['hp']>0)
        if not row['win']:assert j==n-1 and w['status']=='Death'
        if pr:
            snapshots=pr(seed=seed,prefix=w['tape'][:start],actions=t,init=True)
            assert snapshots[-1]['settled']==row['hp']and len(snapshots)==len(t)+1
            assert snapshots[0]['enc'][:2]==[f['enc'],f['room']]
            for h,(step,act,name) in enumerate(row['actions']):
                assert step==start+h and name==snapshots[h]['detail'][act]and snapshots[h+1]['index']==act
        if a=='E':
            r=x['fights'][j];z=r['result']
            assert (z['hp'],z['won'],z['drinks'],z['tape'])==(row['hp'],row['win'],row['potions'],t)
            assert r['offset']==start and z['entry']['enc'][:2]==[f['enc'],f['room']]
            if pr:
                assert all(snapshots[h+1]['paid']==v['paid'] for h,v in enumerate(z['rows']))
            v=checkroots(z,'E')
            if v['audit']=='shallow':shallow.append(str(j))
            tot.update(v['kinds']);tot['actions']+=len(t)
    b1=any(r['entry']['act']==1 and r['room']=='Boss'and t['win'] for r,t in zip(frames,resolved))
    b2=any(r['entry']['act']==2 and r['room']=='Boss'and t['win'] for r,t in zip(frames,resolved))
    assert b2==(w['status']=='Boss2Clear')
    if a=='P2':assert b1==x['clear1']and b2==x['clear2']
    if full:assert b1==bool(w['act2_milestones']['act2_open'])
    return dict(pair=i,arm=a,status=w['status'],terminated=int(full),clear1=int(b1),boss2=int(enc['2Boss']>0),clear2=int(b2),
        fights=n,a2=sum(v for k,v in enc.items()if k[0]=='2'),special=sum(v for k,v in enc.items() if k not in CELLS),
        events=events,actions=tot['actions'],recursive=tot['recursive'],only_shallow=' '.join(shallow),
        end=frames[-1]['enc'],why=reason,whole_s=round(wall/1e9,6),extra_proof_s=round(verify/1e9,6),
        tape=sha(raw(w['tape'])))
def run(tag):
    locked(tag);rows=[];start=time.time()
    with closing(proof.g.Probe('g3'))as pr:
        for i in range(32):
            guard()
            for a in ['P2','E']:
                p=OUT/f'{tag}/natural/{a}/{i:03}.gz';v=read(p)
                assert v['freeze']==FREEZE and v['i']==i and v['arm']==a
                x=outcome((i,a),v['result'],pr,tag)
                rows.append(dict(x,receipt=digest(p)))
            if i%8==7:info('natural readback',i+1,round(time.time()-start))
    exclusive(OUT/f'review/{tag}/natural.json',rows)
    for a in ('P2','E'):
        rr=[r for r in rows if r['arm']==a]
        info(a,{k:sum(r[k] for r in rr)for k in ('terminated','clear1','boss2','clear2','fights','a2','events','special','whole_s')})
if __name__=='__main__':run(sys.argv[1])
