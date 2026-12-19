"""Evidence from historical W roots only. Test F and proposal shifts on disjoint development menus."""
from rp_stats_co import *
from order_review import edges,routes,style
from live_co import local_eval
import math
def review(role,models):
    path=Z/role
    if role=='train':
        data=obj(path/'index.json.gz')
        data['rows']=[[v] if 'status' not in v else v for v in data['rows']]
    else:
        data=obj(path/'admitted.json.gz')
        assert data['source']==pin(path/'index.json.gz')
    groups=defaultdict(Counter);accuracy=defaultdict(Counter);byentry=[];raw=[];actors=defaultdict(Counter)
    skip=[]
    for n,t in enumerate(data['rows']):
        if n%256==0:print(role,n,flush=True);safe()
        if type(t)!=list:skip.append(n);continue
        a=load(t[0]);w=load(a['parent'])['a']['world']
        assert sig(w['tape'])==a['digest']
        stats=Counter();indexed={i['step']:i for i in a['rows']}
        outcomes='win' if a['Y']>0 else 'death'
        h=a['hp']/a['max']
        cells=['all','room/'+a['room'],'source/'+a['source'],'enc/'+a['enc'],'outcome/'+outcomes,
               'hp/'+('<=25%' if h<=.25 else '<=50%' if h<=.5 else '<=75%' if h<=.75 else '>75%')]
        cells+=['offered/'+k for k in a['offers']]+['deployed/'+k for k in a['played']]
        for l,(step,turn,rec) in zip(w['search_log'],a['stats'],strict=True):
            assert l['step']==step and l['turn']==turn
            z=indexed.get(step)
            pairs,details=edges(l,rec)
            assert pairs==(sorted(z['edges']) if z else [])
            details.update(no_pairs=int(not pairs),no_complete=int(rec.get('complete',0)==0))
            if z:
                assert z['options']==sig(l['options'])
                details.update(missing_paths=len(z['missing']),menus=len(z['menus']))
                details['actor_pairs']=sum(u[-1]>=-1 and all(str(i) in z['paths'] for i in u[:2]) for u in pairs)
                details['collisions']=sum(z['x'][str(i)][:40]==z['x'][str(j)][:40] for i,j,*_ in pairs)
            x=Counter(rec);x.update(details);stats.update(x)
            raw.append([n,step,turn,dict(x)])
            bucket='turn/'+str(turn if turn<=5 else '6+')
            groups[bucket].update(x)
            if not pairs or role!='dev':continue
            for model in models:
                seed=model['seed'];idx=list(z['x'])
                y=local_eval(np.array([z['x'][i] for i in idx],dtype='f4'),model['head'])
                fs=dict(zip(map(int,idx),map(float,y),strict=True))
                ref,diff,paths,cards,cost=routes(z,model);actors[seed].update(cost)
                for j in paths:assert paths[j]==l['options'][j]['actions']
                per=defaultdict(Counter)
                for i,j,g,d,s,gap in pairs:
                    m=min(3.,math.log1p(d/6+s/5))
                    b=fs[i]-fs[j]
                    flags=dict(n=1,F=int(b>0),W=int(gap>0),W_tie=int(gap==0),F_tie=int(b==0),margin=int(b>=m),
                               corrected=int(gap<=0 and b>0),new_error=int(gap>0 and b<=0))
                    cats=['all',g,a['room'],outcomes,
                        'gap/'+('conflict' if gap< -1 else 'mid_bad' if gap<-.5 else 'near_bad' if gap<0 else 'tie' if gap==0 else 'near_good' if gap<=.5 else 'far_good')]
                    if -.5<=gap<=.5:cats.append('near')
                    if gap>=-1:cats.append('train_rule')
                    if i in paths and j in paths:
                        base=ref[i]-ref[j];shift=diff[i]-diff[j]
                        flags.update(usable=1,ref=int(base>0),actor=int(base+shift>0),improve=int(shift>0),same=int(shift==0),
                            first_diff=int(paths[i][0]!=paths[j][0]),length=len(paths[i])+len(paths[j]),base=base,shift=shift)
                        cats+=['path/'+style(cards[i],cards[j]),'length/'+('same' if len(paths[i])==len(paths[j]) else 'more' if len(paths[i])>len(paths[j]) else 'less'),
                            'initial/'+('large_loss' if base< -1 else 'loss' if base<0 else 'small' if base<=1 else 'large')]
                    for cat in cats:per[cat].update(flags)
                for cat,v in per.items():
                    v.update(roots=1,rootF=v['F']/v['n'],rootW=v['W']/v['n'],rootM=v['margin']/v['n'])
                    accuracy[seed,cat].update(v)
        stats.update(fights=1,zero_C=int(not a['C']),zero_pairs=int(not stats['comparable']),C=a['C'],failed=int(a['Y']==0),inner=a['inner'])
        for h in cells:groups[h].update(stats)
        byentry.append(dict(id=n,room=a['room'],enc=a['enc'],entry_hp=a['hp'],maximum=a['max'],ending=a['Y'],**stats))
    def table(rows,heads):
        keys=sorted(set().union(*(set(r) for r in rows))-set(heads))
        return [{k:r.get(k,0) for k in heads+keys} for r in rows]
    emit(role+'-roots.json.gz',raw)
    emit(role+'-entries.json.gz',table(byentry,['id','room','enc']))
    csvout(role+'-census.csv',table([dict(cell=g,**s) for g,s in sorted(groups.items())],['cell']))
    if accuracy:
        csvout('rank.csv',table([dict(seed=s,cell=g,**v) for (s,g),v in sorted(accuracy.items())],['seed','cell']))
    return dict(total=groups['all'],technical=skip,actor={str(s):dict(v) for s,v in actors.items()})
def main():
    safe();q=read(Z/'final.json');fit,redo=[load(q[k]) for k in ('fit','training')]
    assert fit['models']==redo['models']
    models=[load(r) for r in fit['models']]
    early=read(Z/'label-review.json')
    admitted=load(redo['admission'])
    assert early['source']==admitted['source']==pin(Z/'train/index.json.gz')
    assert [r[0] if type(r)==list else r for r in admitted['rows']]==load(early['source'])['rows']
    audit=early['review'];dev=review('dev',models)
    assert fit['stats']['pairs']==audit['total']['actor_pairs']
    weights=[]
    for z in models:
        curve=[v for _,v in z['trace']]
        weights.append({**{k:v for k,v in z.items() if k not in ('actor','head','trace')},
            'first32':np.mean(curve[:32],0).tolist(),'last32':np.mean(curve[-32:],0).tolist(),'trace':sig(z['trace'])})
    emit('training.json',dict(train=audit,dev=dev,fit=fit,repeat=redo,weights=weights))
    print(audit,dev)
if __name__=='__main__':
    if sys.argv[1:]==['index']:
        early=review('train',[])
        print(put(Z/'label-review.json',dict(source=pin(Z/'train/index.json.gz'),review=early)))
    else:main()
