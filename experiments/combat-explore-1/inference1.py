"""Paired estimands. A training seed or a fight is never a bootstrap cluster."""
from service1 import *
from statistics import fmean
from math import isfinite
METRICS=['hp','win','drinks','tail','fairy','first','det','inner','applied','options','deployed','queries','C','cpu']
def pair_names(left,right):
    return [(a+str(s) if a!='W' else W,b+str(s) if b!='W' else W) for a,b in [(left,right)] for s in TRAIN]
def boot(obs,levels,clusters,fitseed):
    # obs: ancestor, level, vector. Recompute each stratum denominator in each resample.
    z={s:i for i,s in enumerate(sorted(set(clusters)))}
    data=np.zeros((len(z),len(levels),1+len(obs[0][2])),dtype='f8')
    for s,g,v in obs:
        j=z[s];k=levels.index(g);assert not data[j,k,0]
        data[j,k,0]=1;data[j,k,1:]=v
    n=data.sum(axis=0);means=n[:,1:]/n[:,:1]
    pc=np.random.Generator(np.random.PCG64(fitseed));reps=[]
    spread=data.reshape(len(data),-1)
    for _ in range(40):
        ids=pc.integers(len(z),size=(500,len(z)))
        counts=np.bincount((ids+len(z)*np.arange(500)[:,None]).flatten(),minlength=500*len(z)).reshape(500,-1)
        scores=(counts@spread).reshape(500,len(levels),-1)
        assert scores[:,:,0].min()>0
        reps.append(scores[:,:,1:]/scores[:,:,:1])
    rep=np.concatenate(reps)
    def capture(h,s):
        a,b=np.percentile(s,[2.5,97.5],axis=0)
        return [dict(mean=v,lo=l,hi=r) for v,l,r in zip(h,a,b)]
    return {'balanced':capture(means.mean(0),rep.mean(1)),**{k:capture(means[j],rep[:,j]) for j,k in enumerate(levels)}}
def compare(solo,left,right,common=False):
    names=pair_names(left,right)
    obs=[];changes=Counter()
    for row in solo:
        s,g=row['key'];arms={a['name']:a for a in row['answers']}
        if (common and len(arms)!=10) or any(n not in arms for pair in names for n in pair):continue
        vectors=[]
        for a,b in names:
            x=arms[a];y=arms[b];assert x['entry']==y['entry']
            delta=[x[t]-y[t] if t!='first' else int(x[t]!=y[t]) for t in METRICS]
            vectors.append(delta)
            changes[g,'rescue']+=x['win']>y['win'];changes[g,'loss']+=x['win']<y['win']
            changes[g,'tape']+=x['tape']!=y['tape']
            changes[g,'first']+=x['first']!=y['first']
        v=np.asarray(vectors,dtype='f8')
        obs.append((s,g,[*v.mean(0),*v[:,0],*(np.delete(v[:,0],i).mean() for i in range(3))]))
    assert len({g for _,g,_ in obs})==2
    clusters=[r['key'][0] for r in solo]
    tab=boot(obs,TIERS,clusters,26121891)
    keys=[*METRICS,*[str(s) for s in TRAIN],*['omit'+str(s) for s in TRAIN]]
    result=[]
    for g,t in tab.items():
        for field,col in zip(keys,t,strict=True):
            result.append(dict(pair=left+'-'+right,common=common,room=g,field=field,**col))
    bits={g:sum(h==g for _,h,_ in obs) for g in TIERS}
    summary=dict(hp=tab['balanced'][0],win=tab['balanced'][1],first=tab['balanced'][5],per=bits,
      eligible=len(obs),ancestors=len({s for s,_,_ in obs}),missing=len(solo)-len(obs),seed_means=[r['mean'] for r in tab['balanced'][-6:-3]],
      omission=[r['mean'] for r in tab['balanced'][-3:]],rooms={k:tab[k][0] for k in TIERS},
      paired={g:{k:changes[g,k] for k in ['rescue','loss','tape','first']} for g in TIERS})
    if summary['missing']==0:summary['bounds']=[summary['hp']['mean']]*2
    else:summary['bounds']=None # no asserted upper bound on relic-dependent changes of max HP
    return summary,result
def journeys(allrows):
    names=[W,'G'+str(TRAIN[0]),'E'+str(TRAIN[0])]
    clean={};unknown=[];flat=[]
    for row in allrows:
        outcomes={v['name']:v for v in row.get('bundle',[])}
        if set(outcomes)!=set(names) or any(v['status'] not in ('Death','Boss2Clear') for v in outcomes.values()):
            unknown.append(row['seed']);continue
        clean[row['seed']]=outcomes;flat.extend(outcomes.values())
    totals={};checks={};n=len(allrows);matched=len(clean)
    fields=['act1','reached','boss','clear','hp','max','gold','potions','drinks','battles','deck']
    for v in names:
        r=[a[v] for a in clean.values()]
        totals[v]={**{k:sum(x[k] for x in r) for k in fields},'complete':len(r),
                   'b':sum(x.get('b_passed',0) for x in r),'c':sum(x.get('c_passed',0) for x in r)}
        totals[v]['success_hp']=sum(x['hp'] for x in r if x['clear'])
    for a,b,label in [(names[2],names[1],'E-G'),(names[2],W,'E-W'),(names[1],W,'G-W')]:
        rows=[(s,'all',[t[a][k]-t[b][k] for k in fields]) for s,t in clean.items()]
        scores=boot(rows,['all'],list(clean),26121892)['balanced']
        got=sum(x[2][3]>0 for x in rows);lost=sum(x[2][3]<0 for x in rows)
        checks[label]=dict(zip(fields,scores),saved=got,lost=lost,uncertain=[(got-lost+i*(n-matched))/n for i in (-1,1)])
    return dict(assigned=n,complete=matched,unknown=unknown,arms=totals,differences=checks),flat
def behavior(solo):
    out=[];tags_out=[];strata=[]
    for room in ('both',*TIERS):
        group=[v for v in solo if (room=='both' or v['key'][1]==room) and len(v['answers'])==10]
        folded=[{x['name']:x for x in v['answers']} for v in group]
        for a in ['W','N','G','E']:
            samples=[v for row in group for v in row['answers'] if (v['name']==W if a=='W' else v['name'][0]==a)]
            out.append(dict(room=room,arm=a,battles=len(samples),**{k:sum(x[k] for x in samples) for k in METRICS if k!='first'}))
            for k in ['StrikeIronclad','DefendIronclad','block','exhaust','draw_energy','strength','vulnerable','self_loss','id']:
                counts={}
                for channel in ('offered','used','played'):
                    counts[channel]=sum(v[channel].get(k,0) for v in samples)
                    counts[channel+'_battles']=sum(k in v[channel] for v in samples)
                tags_out.append(dict(room=room,arm=a,tag=k,battles=len(samples),**counts))
        for tag in ['StrikeIronclad','DefendIronclad','block','exhaust','draw_energy','strength','vulnerable','self_loss','id']:
            for yes in (False,True):
                part=[r for r in folded if (tag in r[W]['offered'])==yes]
                if not part:continue
                d=[fmean(r[a]['hp']-r[b]['hp'] for a,b in pair_names('E','G')) for r in part]
                strata.append(dict(room=room,tag=tag,offered_by_W=yes,n=len(part),mean=fmean(d)))
    return out,tags_out,strata
