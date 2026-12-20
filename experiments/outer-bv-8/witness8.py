"""Recount native worlds, current and future supervision, and cold predictions independently of fit and selection."""
from bv import *
from collections import Counter
import numpy as np
from evidence8 import filecheck
import public8 as pub
def observed(a,r):
    w=a['world'];act=r['ov_pre']['act'];step=r['step']
    rows=[f for f in w['settled'] if f['entry_step']>step and (f['floor']>16)==(act==2)]
    assert all(f['entry_step']!=step for f in w['settled'])
    bosses=[f for f in rows if f['room']=='Boss']
    limit=a['status']=='ActionLimit'
    unknown=limit and act==w['ov_end']['act']
    entered=[x for x in w['od_entries'] if x['act']==act]
    elites=pub.pool().names[pub.region(r['ov_pre'])]['Elite']
    raw=[]
    for key in ['O','E',*elites]:
        sub=[x for x in rows if (x['room'] in ['Weak','Normal'] if key=='O' else x['room']=='Elite' if key=='E' else x['enc']==key)]
        raw.extend([np.mean([f['entry']-f['hp'] for f in sub]) if sub and not unknown else None,
            1 if sub else None if unknown else 0,None if unknown else len(sub)])
    b=entered[0]['hp'] if entered else None
    done=int(bool(bosses and bosses[0]['win'])) if not unknown else None
    raw.extend([b,b-bosses[0]['hp'] if bosses else None,done if entered else None,
        1 if entered else None if unknown else 0,done,int(a['status']=='Boss2Clear') if act==1 and not limit else None])
    return raw
def judge(phase):
    import torch
    from model8 import configure
    configure()
    cfg=load(OUT/'protocol.json')['train']
    table=load(U/'cache'/phase/'cache.json')
    rng=np.random.default_rng(82730)
    count=Counter();recovery=Counter();wins=Counter();trials=Counter()
    for i in table['blocks']:
        root=U/'shards'/phase/f'{i:05d}'
        meta=load(root/'meta.gz')
        a=torch.load(root/'cache.pt',map_location='cpu',weights_only=True)
        y=a['labels'].numpy();flags=a['mask'].numpy()
        catalog=load(U/'catalog'/phase/f'{i:05d}.gz')
        branch=[q for q in catalog['branches'] if not q[3]]
        source={r['group']:r for r in catalog['assigned'] if r['accepted']}
        plan=load(U/'plans'/phase/f'{i:05d}.gz')
        lookup={r['group']:r for r in plan['tasks']}
        for key,idx in meta['support'].items():
            ids=[meta['index'][j] for j in idx]
            assert all(v[0]==key for v in ids)
            natural=key in ['world','future']
            if natural:
                ids_to_check=[]
                for way in ['natural','branch']:
                    choose=[j for j in idx if meta['index'][j][3]==way]
                    if choose:ids_to_check.extend(rng.choice(choose,size=min(4,len(choose)),replace=False))
            else:ids_to_check=idx
            cache={}
            for j in ids_to_check:
                k,world,t,source_id,g,slot,foe=meta['index'][j]
                if natural:
                    if source_id=='branch':
                        # A world may have three suffixes with the same step. Check all possible provenances.
                        files=[U/v[4] for v in branch if v[0]==world and v[1]<=t]
                    else:files=[U/phase/f'{world}-L.gz']
                    options=[]
                    for file in files:
                        trace=load(file);w=trace['world']
                        if key=='future':
                            for event in w['rows']:
                                if event['step']==t and event['action']==slot and event['ov']['kind']=='card':
                                    if t not in {z['step'] for z in pub.candidates(trace)}:continue
                                    options.append(observed(trace,event))
                        else:
                            for f,b in zip(w['settled'],w['ov_fights']):
                                if f['entry_step']==t and (f['room']==foe or f['enc']==foe):
                                    loss=f['entry']-f['hp']
                                    options.append([loss,int(not f['win']),loss if f['win'] else None,f['potions']])
                                    recovery[str(f['entry']-b['entry']['hp'])]+=1
                else:
                    assert source[g]['seed']==world and source[g]['step']==t
                    d=lookup[g]
                    assert k==d['protocol']+d['kind'] and d['rep']==1
                    if g not in cache:
                        path=U/'singles'/phase/str(d['ix']//512)/(g+'.gz')
                        if digest(path)!=source[g]['receipt']:path=U/'recovery'/path.relative_to(U)
                        assert digest(path)==source[g]['receipt']
                        result=load(path)
                        assert result['task']==d and not result['failure'] and len(result['rows'])==1
                        cache[g]=result['rows'][0]
                    f=cache[g][slot]
                    assert f['proof']=='FULL' and f['build']==source[g]['builds'][slot]
                    assert k[0]=='R' or not f['spent']
                    loss=f['hp']-f['end']
                    wins[k]+=int(f['win']);trials[k]+=1
                    options=[[loss,int(not f['win']),loss if f['win'] else None,f['spent'] if k[0]=='R' else None]]
                scale=cfg['scale'] if k=='future' else [20,1,20,1]
                ok=False
                for v in options:
                    if not np.array_equal(flags[j,:len(v)],[x!=None for x in v]):continue
                    if all(x==None or abs(float(y[j,c])*scale[c]-x)<2e-5 for c,x in enumerate(v)):
                        ok=True;break
                assert ok,(j,key,world,t,options)
                count[k+'/'+source_id]+=1
    assert sum(trials.values())==sum(table['count'][k] for k in trials)
    filecheck(OUT/(phase+'-tensor-check.json'),dict(rows=count,active=trials,win=wins,possible_opening_deltas=recovery,cache=digest(U/'cache'/phase/'cache.json')))
    print('verified',phase,count,flush=True)
def cold(phase):
    from scoring import Reader
    actor=Reader('pilot' if phase=='takeover' else 'main')
    n=Counter();after=Counter();raw=Counter()
    examples=[]
    for path in sorted((U/'blocks'/phase).glob('*.gz')):
        items=load(path)['receipts']
        # Fixed within-block position, independent of any score.
        for rec in items[:4]+items[-4:]:
            a=load(U/rec['path']);w=a['world']
            assert digest(U/rec['path'])==rec['hash'] and a['model']==actor.identity
            m={v['step']:v for v in a['model_requests'] if v['reason']=='candidate'}
            qs={v['step']:v for v in a['query']}
            for event in w['rows']:
                step=event['step']
                if step not in m:continue
                q=pub.query(w,event,qs[step])
                assert sig(q)==qs[step]['hash']
                expected=actor.choose(q,a['arm'])
                assert all(m[step][k]==v for k,v in expected.items())
                assert expected['choice']==event['action']
                key=a['arm']+'/'+str(event['ov_pre']['act'])
                n[key]+=1;after[key]+=int(expected['choice']!=m[step]['base'])
                raw[key]+=int(expected['choice']==expected['ids'][-1])
                examples.append([a['seed'],a['arm'],step,sig(expected)])
    if phase=='confirm':
        filecheck(OUT/'cold.json',dict(model=actor.identity,n=n,changed=after,skip=raw,signature=sig(examples)))
    print('cold',sum(n.values()),n,flush=True)
def main(job,phase):
    if job=='check':judge(phase)
    elif job=='cold':cold(phase)
    else:raise ValueError(job)
if __name__=='__main__':run(main)
