"""Production stratification. Count people of origin only once per cell, even with multiple routes."""
from dataset import *
def profile(label):
    gate(2200000000,True)
    v=Dataset(VIEW/(label+'.json'),True)
    f,p=v.fights,v.points
    sources=v.enums['source']
    assert len(np.unique(f['trace']))==len(f) and np.array_equal(f['off'],np.cumsum(f['n'],dtype='i8')-f['n'])
    assert f['n'].sum()==len(p)
    assert np.array_equal(p['y'],f['y'][p['battle']])
    assert (f['win']==(f['y']>0)).all() and (p['h']>0).all() and ((p['next']!=-2)==(f['td'][p['battle']]>0)).all()
    assert np.array_equal(np.where(p['next']>=0,p['next'],0),np.where(p['next']>=0,np.arange(len(p))+1,0))
    seed_sets={k:set(f['seed'][f['split']==i].tolist()) for i,k in enumerate(v.enums['split'])}
    assert len(set.union(*seed_sets.values()))==sum(map(len,seed_sets.values()))
    def feature_rows(sub):
        return sub[p['battle']]
    def measure(mask,detail=True):
        ok=mask&(f['n']>0)
        x=f[ok]
        ans=dict(all_fights=int(mask.sum()),no_C=int(mask.sum()-len(x)),fights=len(x),families=len(np.unique(x['seed'])),
                 builds=len(np.unique(x['build'])),entrances=len(np.unique(x['entrance'])),wins=int(x['win'].sum()),C=int(x['n'].sum()),
                 MC=int(x['n'].sum()),W=int(x['n'].sum()),T_fields=int(x['n'].sum()),T_slots=int(x['roster'].sum()),
                 T_v1_species_only=int(x['mapped'].sum()),T_certified=0,TD_chains=int(x['td'].sum()),
                 TD_C=int(x['n'][x['td']>0].sum()),bootstrap=int((x['n'][x['td']>0]-1).sum()))
        if detail:
            member=feature_rows(ok)
            obs=p['obs'][member]
            ans.update(distinct_public_C=len(np.unique(obs)),negative=int(np.count_nonzero((p['h']<p['y'])&member)),
                       TD_families=len(np.unique(x['seed'][x['td']>0])),zero_loss=int(np.count_nonzero((p['h']==p['y'])&member)))
        return ans
    total=[];by_source=[];by_enemy=[];cross=[];progress=[]
    for act in (2,3):
        for k,policy in enumerate(v.enums['policy']):
            for i,sp in enumerate(v.enums['split']):
                subset=(f['policy']==k)&(f['act']==act)&(f['split']==i)
                if not subset.any():continue
                common=dict(policy=policy,partition=sp,act=act)
                summary=measure(subset);total.append(dict(**common,room='all',**summary))
                print(common,summary['fights'],summary['C'],flush=True)
                for e in np.unique(f['enc'][subset]):
                    m=subset&(f['enc']==e)
                    for group in np.unique(f['room'][m]):
                        by_enemy.append(dict(**common,encounter=v.label('enc',e),room=v.label('room',group),**measure(m&(f['room']==group),False)))
                for g,r in enumerate(v.enums['group']):
                    m=subset&(f['group']==g)
                    if not m.any():continue
                    rec=measure(m)
                    if policy=='P0' and act==2 and sp=='train' and r in ('Elite','Boss','Ordinary'):
                        target=32768 if r=='Ordinary' else 8192
                        rec.update(goal=target,gap=max(0,target-rec['fights']),family_gap=max(0,target-rec['families']))
                    total.append(dict(**common,room=r,**rec))
                    for a in np.unique(f['source'][m]):
                        z=m&(f['source']==a)
                        by_source.append(dict(**common,source=v.label('source',a),room=r,**measure(z)))
                    if policy=='P0' and act==2:
                        known={l:set() for l in ('seed','build','entrance','obs')}
                        for stage,names in [('prior',['act']),('historical-Legacy',['legacy']),
                                ('historical-alternatives',['routes','diverse']),('new',['paired','fresh'])]:
                            part=m&np.isin(f['source'],[sources.index(t) for t in names if t in sources])&(f['n']>0)
                            x=f[part];inc={}
                            for field in known:
                                values=set(x[field].tolist() if field!='obs' else p['obs'][feature_rows(part)].tolist())
                                inc[field+'_overlap']=len(known[field]&values);inc[field+'_new']=len(values-known[field])
                                known[field]|=values
                            cross.append(dict(partition=sp,room=r,stage=stage,unique_paths=len(x),**inc))
                if act==2 and sp=='train' and policy=='P0':
                    ix=subset&(f['source']==sources.index('fresh'))&(f['n']>0)
                    for tier in ('Ordinary','Elite','Boss'):
                        a=ix&(f['group']==v.number('group',tier))
                        high=int(np.max(f['shard'][ix]))+1
                        low=int(np.min(f['shard'][ix]))
                        for l in range(low,high,128):
                            progress.append(dict(first=(l-low)*16,last_exclusive=min(l+128-low,high-low)*16,
                                room=tier,**measure(a&(f['shard']>=l)&(f['shard']<l+128),False)))
    tag='' if label=='release' else label+'-'
    for name,data in [('inventory',total),('sources',by_source),('encounters',by_enemy),('overlap',cross),('fresh-waves',progress)]:
        table(tag+name+'.csv',data)
    emit(tag+'coverage.json',dict(archive=pin(v.path),sources=v.index['sources'],counts=v.index['counts'],
         partitions={k:len(s) for k,s in seed_sets.items()},length=len(f),C=len(p),TFPS='v0.113.0/A10/act1 only',
         cells=total))
if __name__=='__main__':profile(sys.argv[1])
