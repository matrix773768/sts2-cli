"""Group RP8 paired rows by (menu root, enemy, condition) with exact branch ancestry."""
from rp_plan9 import *
from rp_query8 import actions,endpoint,request
from dataset8 import index_set,scale8,public8,assemble,np
from collections import defaultdict
from statistics import fmean
import hashlib,math,gc

def source():
    files=['problems.json.gz','corpus.json.gz','index.json.gz','partition.json.gz','audit.json.gz']
    pins=fast(PR/'manifest.json')
    assert all(sha(PR/k)==pins[k] for k in files)
    return [fast(PR/k) for k in files]

def group_stream(records,seed):
    rng=np.random.default_rng(seed)
    by=defaultdict(list)
    for i,g in enumerate(records):by[g['seed']].append(i)
    w=[by[s] for s in sorted(by)]
    perm=rng.permutation(len(records))
    extra=RULES['steps']*RULES['groups']-len(perm)
    drawn=rng.integers(len(w),size=extra)
    rest=np.empty_like(drawn)
    for j,v in enumerate(w):
        yes=drawn==j
        rest[yes]=rng.choice(v,yes.sum())
    x=np.concatenate((perm,rest)).reshape(RULES['steps'],RULES['groups']).astype('<i8')
    assert len(np.unique(x[:RULES['check']]))==len(records)
    return x
def stream_pin(draw):
    return dict(digest=hashlib.sha256(draw.tobytes()).hexdigest(),uses=np.bincount(draw.flatten()).tolist())

def semantics(u,t):
    assert t['seed']==u['seed'] and t['enemy'] in ALL[u['region']]
    assert t['moves']==actions(u) and len(t['moves'])==4
    for m in u['menus']:
        assert len(m['offers'])==len(m['ench'])==3 and len(m['options'])==4
        assert [o['stored'] is None for o in m['options']]==[False,False,False,True]
    end=[]
    for seq in t['moves']:
        assert len(seq)==len(u['menus'])
        x,y=assemble(u,seq),endpoint(u,seq)
        assert y['deck']==x['deck'] and len(y['deck'])==len(u['start']['deck'])+sum(a!=3 for a in seq)
        end.append(dict(branch=seq,terminal=sig(y),H=sig(public8(x,'H')),N=sig(public8(x,'N'))))
    return dict(prefix=sig([u['ref'],u['tape'][:u['step']],u['step'],u['start']]),
        menus=sig(u['menus']),end=end)
def grouping(db,d,idx,part,audit):
    x=d['data']['train']
    y,by,_=index_set(x,True)
    dev=d['data']['dev']
    check,dy,_=index_set(dev,False)
    assert set(by)==set(d['meta']['worlds']) and not set(dy)&set(by)
    assert set(by)<=set(part['plan']['old']['train']) and set(dy)==set(part['plan']['old']['dev'])
    missing=[a['t'] for a in audit['unresolved'] if a['t']['g']=='train']
    assert [b['t'] for b in x]==[t for t in part['panel']['units']['train'] if t not in missing]
    assert [b['t'] for b in dev]==part['panel']['units']['dev']
    assert len(x)==2640 and len(missing)==1
    rows=[];evidence={};values=defaultdict(list)
    start=0
    for i,b in enumerate(x):
        t=b['t'];u=db[t['id']];p=t['prior']
        assert p['hp']=='full' and p['role']=='train' and b['task']==sig(t)
        assert t['tag']==p['group']+'/'+t['id']
        assert all(t[k]==p[k] for k in ['id','moves','enemy','n','seed'])
        state=semantics(u,t)
        assert evidence.setdefault(t['id'],state)==state
        for k in range(t['n']):
            slots=[start+j*t['n']+k for j in range(4)]
            point=None
            for a,where in enumerate(slots):
                r=idx[where]
                n,h=[b[v][where-start] for v in ('N','H')]
                assert all(r[z]==t[z] for z in ('seed','enemy','id'))
                assert r['state']==state['end'][a]['H'] and r['row']==where
                assert r['n_receipt']==b['normal']['receipt'] and r['receipt']==b['receipt']
                q,actor=request(u,t,a,k,'N')
                assert q['prefix']==u['tape'][:u['step']]
                assert [v['pick'] for v in q['rp6']['items']]==t['moves'][a]
                pair=(str(q['key']),actor)
                if point is None:point=pair
                assert pair==point==(r['key'],r['actor'])
                for arm,v in [('N',n),('H',h)]:
                    assert (v['key'],v['actor'])==pair and (v['a'],v['k'])==(a,k)
                    assert v['h']==arm and v['proof'] and v['net']==r[arm]==v['start']-v['end']
                    assert v['start']==(999 if arm=='H' else u['start']['max'])
                values[t['enemy']].append(h['net'])
            rows.append(dict(j=len(rows),block=i,id=u['id'],kind=u['kind'],depth=len(u['menus']),seed=u['seed'],
                enemy=t['enemy'],k=k,engine=point[0],actor=point[1],rows=slots))
        start+=len(t['moves'])*t['n']
    assert start==len(y)==len(idx)==14932 and len(rows)==3733 and len(by)==227
    assert sorted(a for r in rows for a in r['rows'])==list(range(start))
    for a in ('engine','actor'):assert len(set(z[a] for z in rows))==len(rows)
    states=len({i['state'] for i in idx})
    assert states==5962 and len(values)==24
    s0=scale8(y)
    assert s0==d['meta']['scale']
    scales=[]
    for e,v in sorted(values.items()):
        se=max(20.,math.sqrt(fmean(x*x for x in v)))
        scales.append(dict(enemy=e,tier=e.split('_')[-1],actions=len(v),groups=len(v)//4,
            deaths=v.count(999),death_rate=v.count(999)/len(v),rms=se,weight=(s0/se)**2))
    flows=[stream_pin(group_stream(rows,s)) for s in RULES['draws']]
    return dict(groups=rows,branches=evidence,scale=s0,scales=scales,worlds=len(by),states=states,
        actions=len(idx),Ndev=len(check),dev_worlds=len(dy),streams=flows,missing=missing,manifest=sha(PR/'manifest.json'))
def domains(group,db,plan,d,obs):
    oldkeys=set();oldactors=set()
    for v in [b['N'] for b in d['data']['train']+d['data']['dev']]+[b['rows'] for seq in obs.values() for b in seq]:
        oldkeys.update(q['key'] for q in v)
        oldactors.update(q['actor'] for q in v)
    train={h:{s[h] for unit in group['branches'].values() for s in unit['end']} for h in ['H','N']}
    seen={};actors={};overlap=[];sources=set()
    for u in db.values():
        assert u['seed'] in plan['order']['held']
        assert u['ref']['path'].startswith('experiment-logs/outer-replay-9/main/origins/held/')
        for j in range(4):
            for h in train:
                ident=sig(public8(assemble(u,[j]),h))
                if ident in train[h]:overlap.append(dict(id=u['id'],a=j,protocol=h,state=ident))
        sources.add(u['seed'])
    keys=[]
    for g,tasks in make_tasks(db,plan['order']['held']).items():
        for t in tasks:
            u=db[t['id']]
            for k in range(t['n']):
                groupkey=[g,t['id'],t['enemy'],k]
                for j in range(4):
                    q,a=request(u,t,j,k,t['arms'])
                    key=str(q['key'])
                    assert key not in oldkeys and a not in oldactors
                    assert seen.setdefault(key,groupkey)==groupkey and actors.setdefault(a,groupkey)==groupkey
                keys.append(dict(panel=g,id=t['id'],enemy=t['enemy'],k=k,key=key,actor=a))
    assert len(keys)==len(seen)==len(actors)
    return dict(keys=keys,overlap=overlap,eligible=len(sources),prior_keys=len(oldkeys),prior_actors=len(oldactors))
def run():
    gate(500000000)
    gc.disable()
    db,d,idx,part,audit=source()
    plan=read(PLAN)
    assert plan['rules']==RULES and not LOCK.exists()
    out=grouping(db,d,idx,part,audit)
    print('verified',out['worlds'],out['states'],out['actions'],len(out['groups']),out['scale'],flush=True)
    if not GROUPS.exists():print(put5(GROUPS,out))
    else:assert fast(GROUPS)==out
    blind=fast(TEST)
    assert blind['units']==make_tasks(blind['db'],plan['order']['held'])
    a=domains(out,blind['db'],plan,d,fast(PR/'observations.json.gz'))
    print(len(a['keys']),a['eligible'],len(a['overlap']))
    print(put5(DES/'keys.json.gz',a))
if __name__=='__main__':run()
