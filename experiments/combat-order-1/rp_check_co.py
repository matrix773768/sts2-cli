"""Final audit of witnesses, identities, all retained decisions and anonymous estimates."""
from rp_stats_co import *
from order_review import independently_pick
from rp_arena_co import panel
import recompute_co,learn_co,torch
def confirm(role):
    seq,ref,refs,arms=panel(role)
    p=Z/role;v=read(p/'arena.json');q=obj(p/'audit.json.gz')
    assert q['source']==pin(p/'arena.json') and ref==v['panel']
    if v.get('cut'):
        assert v['planned']==len(seq)
        seq=seq[:len(v['raw'])]
    verified=obj(p/'verified.json.gz')
    assert verified['source']==pin(p/'trips.json.gz')
    counts=Counter();exceptions=[];changed=Counter();rootset=set()
    for i,(item,record,result) in enumerate(zip(seq,v['raw'],q['rows'],strict=True)):
        if i%16==0:safe();print(role,i,len(seq),flush=True)
        assert result['ref']==record
        k=(result['seed'],result['room'])
        assert k==(item['seed'],item['room']) and k not in rootset;rootset.add(k)
        raw=load(record)
        assert item==raw['item'] and raw['issues']==result['issues']
        exceptions.extend([i,t] for t in raw['issues'])
        ans={z['name']:z for z in result['answers']}
        assert set(ans)|set(raw['issues'])==set(arms) and not set(ans)&set(raw['issues'])
        for t,z in ans.items():
            a=raw['answers'][t];arm,b,s=arms[t]
            assert a['certified'] and a['tensor']==WEIGHT['hash'] and z['tape']==sig(a['world']['tape'])
            assert a['co_version']==[arm,b,s] and not a['info']['invalid']
            f,=a['world']['settled']
            assert f['hp']==z['hp'] and int(f['win'])==z['win'] and len(f['cs'])==z['C']
            assert (not z['switch'] or arm in ('L','R','RL','ALL')) and len(z['changes'])==z['switch']
            assert not b or b in [96,*plan_cached['extra']]
            assert b or z['transitions']==z['b']==z['F']==z['W']==0
            counts.update(full=1,B=z['b'],override=z['B_used'],decisions=len(a['world']['search_log']),F=z['F'],C=z['C'],
                          compressed=0,switch=z['switch'],lost=sum(bool(r[3]) for r in z['changed']))
            for l in a['world']['search_log']:
                x=l['co'];meta=x.get('local');steps=l['stats']['steps']
                assert x['limit']==b and steps<=b and x['actor']==(s if arm in ('A','ALL') else 0)
                if not meta or not meta[2]:continue
                independently_pick(l,arm)
                old,new,how=meta
                if old!=new:
                    link=how['link'];changed[link[1]+str(link[0]) if type(link)==list else link]+=1
                    if arm=='R':assert link[:2]==[1,'H']
                    if arm in ('RL','ALL') and type(link)==list:assert link[:2]!=[-1,'H']
                    left,right=[l['options'][q]['end'] for q in [how['old'],how['new']]]
                    counts['more_exhaust']+=int(len(right['exhaust'])>len(left['exhaust']))
                    counts['less_power']+=int(left['powers']!=right['powers'])
                    counts['less_stock']+=int(len(left['potions'])>len(right['potions']))
        counts['compressed']+=record['bytes']
    assert counts['full']==q['n'] and counts['full']+len(exceptions)==v['n']
    assert sum(changed.values())==counts['switch']
    return dict(donors=verified['n'],donor_issues=sum('issue' in z for z in verified['rows']),
        entries=len(seq),attempts=v['n'],missing=exceptions,ancestors=len({s for s,g in rootset}),reasons=changed,**counts)
def train():
    proof=read(L/'training.json');ck=read(Z/'final.json');seeds0=seeds('train')
    assert ck['recipe']==pin(Z/'lock.json')
    assert proof['fit']==load(ck['fit']) and proof['repeat']==load(ck['training'])
    out=[]
    for seed,v in zip(seeds0,proof['repeat']['models'],strict=True):
        z=load(v);assert z['seed']==seed
        for ref,d in z['chain']:
            q=torch.load(open_pin(ref),map_location='cpu',weights_only=True)
            assert learn_co.digest(q)==d
        h=q['head'];head=[h['0.weight'].tolist(),h['0.bias'].tolist(),h['2.weight'][0].tolist()]
        assert z['head']==head and z['actor'][1:]==q['actor'].tolist() and q['step']==z['steps']
        out.append(dict(seed=seed,steps=q['step'],checkpoint=d,export=z['hash']))
    return out
def main():
    global plan_cached
    safe();physical();plan_cached=plan()
    assert plan_cached['tier']==next(k for k in ['L','M','S','minimum'] if plan_cached['trials'][k]['ok'])
    for name,h in plan_cached['sources'].items():assert sha(D1/name)==h,name
    for ref in plan_cached['pins']:open_pin(ref)
    approved=train()
    regs=obj(Z/'reserve.json.gz');new=sum(regs['roles'].values(),[])
    assert len(new)==len(set(new)) and not set(new).intersection(obj(SI/'reserved.json.gz'))
    slate=obj(Z/'slate.json.gz')
    historical=sum(slate.values(),[])
    for j in [1,2,3]:assert len({r[j] for r in historical})==len(historical)
    assert not set(r[3] for r in historical)&set(new)
    assert all(len({q[k] for q in regs['reserved']})==len(new) for k in regs['keys'])
    proof={role:confirm(role) for role in ('confirm','dev','pilot')}
    for phase in ['demo','whole']:
        if phase=='whole' and not plan_cached['j']:continue
        p=Z/phase;g=obj(p/'games-full.json.gz');records=load(g['source'])
        assert [r['seed'] for r in g['rows']]==ids()[phase][:len(g['rows'])]
        assert len(g['rows'])==(8 if phase=='demo' else plan_cached['j'])
        for ref,row in zip(records['records'],g['rows'],strict=True):
            arms=load(ref)['arms']
            for x in row['rows']:
                a=arms[x['name']]
                assert valid(a,W) and x['clear']==int(a['status']=='Boss2Clear')
                for l in a['world']['search_log']:
                    if 'co' in l:independently_pick(l,'W' if x['name']=='W96' else 'ALL')
    for row in obj(Z/'cases.json.gz')['rows']:open_pin(row['ref'])
    assert len(obj(Z/'cases.json.gz')['rows'])==6
    result=recompute_co.verify()
    import curves_co
    curves_co.write()
    assert result['rows']==proof['confirm']['full']
    old=[]
    for path in [SI,CEX,CD,U,V,X]:
        old.extend(p.name for p in (path/'work').glob('*') if p.stat().st_mtime>=BEGIN.timestamp())
    assert not old
    for n,q in [('lock',plan_cached),('freeze',read(Z/'final.json')),('tests',dict(abstract=read(Z/'smoke.json'),pilot=read(Z/'unit.json'),private=read(Z/'private.json')))]:emit(n+'.json',q)
    emit('review.json',dict(verified=True,roles=proof,prior=regs['excluded'],reserved=len(new),train_replay=len(historical),
        frozen=approved,recomputed=result,old_scratch=old,hashes={p.name:sha(p) for p in L.iterdir() if p.is_file() and p.name!='review.json'}))
    print(proof['confirm'],result)
if __name__=='__main__':main()
