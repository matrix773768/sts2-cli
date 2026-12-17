from codec14 import *
from pools14 import pools,digest,quota,recreate,Counter
def main14():
    safe()
    gc.disable()
    m=fast(LAST/'membership.json.gz')
    z=fast(ORDER)['items']
    feat=fast(CACHE/'fields.json.gz')
    groups=pools()
    for salt in [1401,1402]:
        for arm,idx in recreate(m,salt).items():
            assert np.array_equal(groups[arm+str(salt)],idx)
    assert len(m)==len(z)==len(feat)==23992
    for i,(a,b) in enumerate(zip(m,z)):
        assert a['index']==i+1 and a['id']==b['q']['id'] and a['seed']==b['q']['seed']
        assert a['input']==b['q']['input'] and a['task']==b['task'] and a['receipt']==b['receipt']['sha256']
    device=r.init_device()
    packs=cached('train',device)[0]
    predicted=np.array([r.pred(r.load(seed).to(device),packs).reshape(-1,4) for seed in r.RUNS])
    scores=predicted.mean(0)
    info=[];strata=[];counts=[];pairs=[]
    for name,sel in groups.items():
        safe()
        rows=[m[i] for i in sel]
        freq=Counter(x['seed'] for x in rows)
        quota_count=Counter(map(quota,rows))
        if name!='full':assert quota_count==Counter(map(quota,m[:11996]))
        for key,n in sorted(quota_count.items()):
            strata.append(dict(pool=name,source=key[0],act=key[1],band=key[2],enemy=key[3],n=n))
        for k,dist in [('floor',Counter(d['floor'] for d in rows)),('region',Counter(feat[i][0] for i in sel)),
                       ('menus_per_world',Counter(freq.values()))]:
            counts.extend(dict(pool=name,attribute=k,value=v,n=c) for v,c in sorted(dist.items()))
        entry=dict(pool=name,sequence0=digest(sel),menus=len(rows),labels=len(rows)*4,worlds=len(freq),
            effective=len(sel)**2/sum(k*k for k in freq.values()),per_world=len(rows)/len(freq),maximum=max(freq.values()),
            permanent=len({q['permanent'] for q in rows}),builds=len({q['build'] for q in rows}),
            public=len({x for q in rows for x in q['post']}),strata=len(quota_count))
        for label,v in [('size',[feat[i][1] for i in sel]),('hp',[feat[i][2] for i in sel]),
                        ('relics',[feat[i][3] for i in sel]),('floor',[m[i]['floor'] for i in sel]),
                        ('v7',scores[sel].flatten())]:
            for k,v0 in zip(('mean','sd','p10','median','p90'),[np.mean(v),np.std(v),*np.percentile(v,[10,50,90])]):
                entry[label+'_'+k]=float(v0)
        info.append(entry)
    for salt in ('1401','1402'):
        w,dens=(groups[arm+salt] for arm in ('wide','dense'))
        assert all(quota(m[i])==quota(m[j]) for i,j in zip(w,dens))
        sw,sd=[{m[i]['seed'] for i in arr} for arr in (w,dens)]
        pairs.append(dict(salt=salt,wide=len(sw),dense=len(sd),ratio=len(sw)/len(sd),overlap_worlds=len(sw&sd),
                   overlap_menus=len(set(w)&set(dens)),eligible=len(sw)>=1.25*len(sd)))
    table('pools.csv',info);table('quotas.csv',strata);table('distribution.csv',counts)
    emit('pairs.json',dict(pairs=pairs,indices=sha(PLAN14),pool_sha=sha(RES/'pools.csv'),
                 v7=sha256(predicted.tobytes()).hexdigest(),order=sha(ORDER),
                 across={a:len(set(groups[a+'1401'])&set(groups[a+'1402'])) for a in ('wide','dense')}))
    print(pairs,flush=True)
if __name__=='__main__':main14()
