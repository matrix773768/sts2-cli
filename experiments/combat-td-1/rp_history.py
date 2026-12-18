"""Bind each observation to its raw FULL battle, global step and tensor, without adjacent-row joins."""
from night import *
from act2_c_inventory import partition,ZONES,ARMS,SCHEMA
from concurrent.futures import ProcessPoolExecutor
import gc

AUD=JOB/'data'
def check_registry():
    original=read(A/'archive.json')
    assert original['external_index']==sha(A/'external-index.json')
    assert sha(A0/'external-index.json')=='2d00128175b03fed011e581d6e1dfc7bacf12c671f2e9be8cd976232b9fbae03'
    for k,v in original['source'].items():
        if k.startswith('experiments/m1-rep-22-act2-1/') and k.endswith('.py'):assert sha(REPO/k)==v
    pins={v['path']:v for v in read(A/'external-index.json')+read(A0/'external-index.json')}
    anchor=original['runs']['l1-v1']['result'][0]
    src=open_pin(anchor)
    assert src==L1/'result.json'
    l1=read(src);plan=read(open_pin(l1['plan']))
    assert plan['production'] and plan['policy']==sha(POLICY) and plan['schema']==SCHEMA
    assert plan['initial']==read(POLICY)['b40'] and plan['encoder']==sha(REPO/'engine/CombatValue/encode.py')
    assert plan['prior_archive']==sha(A0/'archive.json')
    old=read(open_pin(plan['evidence']))
    assert plan['evidence']==pins[plan['evidence']['path']]
    seeds=[]
    for i,(x,y) in enumerate(zip(old['parts'],l1['parts'],strict=True)):
        assert x['part']==i==y['part'] and x['seeds']==y['seeds'] and x['raw']==y['source']
        for q in ('source','tensors','public'):assert pins[y[q]['path']]==y[q]
        seeds.extend(y['seeds'])
    assert len(seeds)==len(set(seeds))==1024
    assert plan['split']=={s:[x for x in seeds if partition(x)==s] for s in ('train','dev')}
    assert len(l1['parts'])==256
    return l1
def expand(b,cards):
    x=dict(b)
    for k in ZONES:x[k]=[cards[i] for i in b[k]]
    x['bag']=[[cards[i],n] for i,n in b['bag']]
    return x
def shard(item):
    gate()
    p=item['part'];dest=AUD/'parts2'/f'{p:03}.json.gz'
    if dest.exists():
        assert obj(dest)['anchor']==sig(item)
        return pin(dest)
    gc.disable();gc.collect()
    worlds=obj(open_pin(item['source']))
    public=obj(open_pin(item['public']))
    assert public['source']==item['source'] and public['schema']==SCHEMA
    cards=public['cards']
    with np.load(open_pin(item['tensors']),allow_pickle=False) as f:
        meta,ptr,table0,val=[f[k] for k in ('meta','ptr','table','values')]
        assert np.array_equal(f['loss'],meta[:,4]-meta[:,5])
    assert len(meta)==item['C'] and np.isfinite(table0).all()
    assert item['seeds']==[w['seed'] for w in worlds]
    lookup={};steps=Counter()
    for world in worlds:
        s=world['seed'];assert set(world['arms'])==set(ARMS)
        for arm,r in world['arms'].items():
            proof=r['proof'];w=r['world'];info=r['result']
            assert r['verified'] and proof['actual'] and proof['outside'] and not info['invalid']
            assert s==r['seed'] and info['arm']=='B2-NBC'
            for k in ('b','c'):
                c=proof['counts']
                assert len(info[k+'_receipts'])==c.get(k+'_quotes',0)
                if k+'_submitted' not in c:assert not info[k+'_receipts']
                assert c.get(k+'_submitted',0)==c[k+'_passed']
            entries={v['step']:v for v in w['ov_fights'] if v['entry']['act']==2}
            for f in w['settled']:
                step=f['entry_step']
                if step not in entries:continue
                index=(s,arm,step)
                assert index not in lookup
                lookup[index]=(w,f,entries.pop(step))
            assert not entries
    assert len(lookup)==len(public['fights'])==item['fights']
    result=[];pos=0
    for i,u in enumerate(public['fights']):
        s=u['seed'];split=partition(s);act=u['arm'];start=u['entry_step']
        w,f,e=lookup.pop((s,act,start))
        assert u['proof_index']==[s,act] and u['split']==split and u['entry']==e['entry']
        assert f['enc']==e['enc']==u['encounter'] and f['room']==e['room']==u['room']
        assert f['floor']==e['floor']==u['floor']
        assert f['before']==u['before'] and f['after']==u['after'] and f['win']==u['win']
        assert f['hp']==u['end_hp'] and isinstance(f['win'],bool) and (f['hp']>0)==f['win']
        y=f['hp'] if f['win'] else 0
        assert u['valid'] and u['y']==y
        assert [cards[x] for x in u['deck']]==[w['cards'][x] for x in f['deck']]
        actions={k:(id0,m) for k,id0,m in f['actions']}
        assert list(actions)==list(range(start,start+len(f['actions'])))
        assert all(w['tape'][k]==v[0] for k,v in actions.items())
        room=f['room'];tier=TIERS.index(room) if room in TIERS else -1
        before=pos;steps_here=[];turns=[];observations=[]
        for j,((k,b),(seq,ok,board)) in enumerate(zip(f['cs'],u['points'],strict=True)):
            assert k==seq and k in actions and expand(board,cards)==b
            assert ok and b['phase']=='PlayerTurnStart' and b['terminal'] is None and b['hp']>0
            assert not steps_here or k>steps_here[-1]
            turns.append(b['turn']);steps_here.append(k)
            assert list(meta[pos])==[s,int(split=='dev'),i,tier,b['hp'],y,1+len(b['enemies']),k]
            ix=val[ptr[pos]:ptr[pos+1]]
            assert len(ix)>0 and ix.min()>0 and ix.max()<len(table0)
            observations.append([k,b['hp'],sha256(table0[ix].tobytes()).hexdigest(),b['turn']])
            pos+=1
        last=max(actions) if actions else start-1
        pending=[k for k,(_,m) in actions.items() if m=='EndTurn' and k not in steps_here and k!=last]
        other=[(k,actions[k][1]) for k in steps_here if actions[k][1]!='EndTurn']
        if pending:steps['intermediate_end_not_C']+=len(pending)
        if other:steps['other_to_C']+=len(other)
        if turns!=list(range(2,len(turns)+2)):steps['turn_gap']+=1
        if last in actions and actions[last][1]=='EndTurn' and last not in steps_here:steps['terminal_end']+=1
        steps['observations']+=len(observations)
        result.append(dict(part=p,ordinal=i,seed=s,arm=act,step=start,end=last,split=split,room=room,enemy=f['enc'],
                   entry=f['entry'],Y=y,win=int(f['win']),rows=observations,pending=pending,other=other,
                   loss=f['entry']-y,first=before,source=sig(f)))
    assert not lookup and pos==len(meta)
    return put(dest,dict(anchor=sig(item),battles=result,counts=steps))
from hashlib import sha256
def run(limit):
    inventory=check_registry()
    at=time.perf_counter();refs=[];counts=Counter()
    with ProcessPoolExecutor(6 if limit>4 else 1) as pool:
        for f in pool.map(shard,inventory['parts'][:limit]):
            refs.append(f);counts.update(obj(open_pin(f))['counts'])
            if len(refs)%16==0 or len(refs)==limit:print('history',len(refs),counts,round(time.perf_counter()-at,1),flush=True)
    if limit==256:
        assert counts['observations']==inventory['C']
        if not (AUD/'bound.json').exists():put(AUD/'bound.json',dict(parts=refs,index=pin(L1/'result.json'),counts=counts))
if __name__=='__main__':run(int(sys.argv[1]))
