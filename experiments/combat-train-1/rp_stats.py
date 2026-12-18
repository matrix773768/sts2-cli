"""Read the native receipts after the 13-lane experiment is complete."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from session import *
from concurrent.futures import ProcessPoolExecutor
VERS=('P0',*NAMES)
def paired_menu(a,b):
    old={v['step']:v for v in a['info']['b_receipts']}
    new={v['step']:v for v in b['info']['b_receipts']}
    wa,wb=a['world'],b['world']
    seen=flip=quote=threshold=0
    for x,y in zip(wa['search_log'],wb['search_log']):
        t=x['step']
        if wa['tape'][:t]!=wb['tape'][:t] or y['step']!=t:break
        if not x.get('scores') or not y.get('scores'):continue
        if x['options']!=y['options']:break
        seen+=1
        i=x.get('chosen',x.get('score_only'));j=y.get('chosen',y.get('score_only'))
        if t in old and t in new:
            quote+=1;threshold+=old[t]['applied']!=new[t]['applied']
            i,j=old[t]['chosen'],new[t]['chosen']
        flip+=i!=j
    return dict(shared=seen,changed=flip,shared_B=quote,changed_B=threshold,
                tape=int(wa['tape']!=wb['tape']))
def read_one(ref):
    import gc
    gc.disable()  # JSON objects never contain cycles. Drop by refcount before next receipt.
    raw=obj(open_pin(ref));q=raw['item'];a=raw['answers']
    assert set(a)==set(VERS)
    out=[]
    for name in VERS:
        m=a[name];s=m['summary'];i=m['info'];t=i['native_profile']
        assert m['version']==name and m['certified'] and not i['invalid']
        assert s['win']==(s['Y']>0)
        count=lambda k:sum(v for x,v in m['lanes'].items() if x.endswith('/'+k))
        encode=sum(x.get('c_encode_pack_other_ns',0) for x in i['host']['C_score'].values())
        out.append(dict(seed=q['seed'],room=q['room'],entry=q['start'],enc=q['enc'],hp=s['entry'],name=name,
            Y=s['Y'],win=int(s['win']),potions=s['potions'],**s['revive'],C=len(m['world']['settled'][0]['cs']),
            det=count('det'),inner=count('inner'),submitted=m['conditional']['submitted'],quotes=s['b_quotes'],applied=s['b_applied'],
            search=s['search_steps'],cpu=m['cpu_ns']/1e9,wall=m['wall'],run=s['run_s'],prefix=t['prefix_ns']/1e9,
            forward=s['c_forward_ns']/1e9,encode=encode/1e9,search_envelope=s['run_s']-(t['prefix_ns']+s['c_forward_ns']+encode)/1e9,
            proof_trace=m['wall']-s['run_s'],inner_proof=m['conditional']['seconds'],**paired_menu(a['P0'],m)))
    return out
def multipliers(seed,rooms):
    fam,g=np.unique(seed,return_inverse=True);n=len(fam)
    rng=np.random.Generator(np.random.PCG64(26121890))
    for _ in range(100):
        ix=rng.integers(n,size=(200,n),dtype='i8')
        c=np.bincount((ix+np.arange(200)[:,None]*n).ravel(),minlength=n*200).reshape(200,n)
        yield c[:,g]
def groups():
    ledger={}
    for label,active in [('all',SEEDS),*((str(s),[s]) for s in SEEDS),*((f'omit-{s}',[i for i in SEEDS if i!=s]) for s in SEEDS)]:
        def tid(s,arm):return VERS.index(f'{s}-{arm}')
        def pairs(b,a):return [(tid(s,b),tid(s,a)) for s in active]
        n40=pairs('W40-TD','W40-MC');n160=pairs('W160-TD','W160-MC')
        wm=pairs('W160-MC','W40-MC');wt=pairs('W160-TD','W40-TD')
        for k,li in [('TD-MC',n40+n160),('W160-W40',wm+wt),('TD-MC@40',n40),('TD-MC@160',n160),
                     ('W160-W40@MC',wm),('W160-W40@TD',wt)]:
            ledger[label,k]=li
        for arm in ARMS:ledger[label,arm+'-P0']=[(tid(s,arm),0) for s in active]
    return ledger
def analyze(raw):
    allrows=[x for sub in raw for x in sub]
    def arr(k):return np.asarray([x[k] for x in allrows]).reshape(len(raw),len(VERS))
    seeds=arr('seed')[:,0];room=arr('room')[:,0]
    yy=arr('Y');wins=arr('win')
    yv=np.column_stack([yy,wins*100])
    boot={g:[] for g in TIERS}
    for counts in multipliers(seeds,room):
        for g in TIERS:
            z=counts[:,room==g].astype('f8')
            boot[g].append(z@yv[room==g]/z.sum(1)[:,None])
    boot={g:np.concatenate(z) for g,z in boot.items()}
    boot['balanced']=sum(boot.values())/2
    rows=[];vers=[];rates=[]
    both='balanced'
    allmasks={**{g:room==g for g in TIERS},both:np.ones(len(room),bool)}
    for g,m in allmasks.items():
        def mean(x):
            if g!=both:return float(x[m].mean())
            return sum(float(x[room==r].mean()) for r in TIERS)/2
        def interval(coeff):
            h=boot[g][:,:13]@coeff;w=boot[g][:,13:]@coeff
            l,u=np.percentile(h,[2.5,97.5]);p,q=np.percentile(w,[2.5,97.5])
            return dict(lo=l,hi=u,win_lo=p,win_hi=q)
        for name in ('P0',*NAMES,*ARMS):
            c=[j for j,k in enumerate(VERS) if k==name or k.endswith('-'+name)]
            def sums(k):return int(arr(k)[m][:,c].sum())
            def average(k):return mean(arr(k)[:,c])
            vers.append(dict(room=g,name=name,pairs=m.sum()*len(c),ancestors=len(set(seeds[m])),unresolved=0,
                    **{k:average(k) for k in ('Y','win','potions','fairy','lizard')},
                    **{k:sums(k) for k in ('det','inner','submitted','quotes','applied','shared','changed','shared_B','changed_B','tape')}))
            rates.append(dict(room=g,name=name,**{k:average(k) for k in
                ('cpu','wall','run','prefix','forward','encode','search_envelope','proof_trace','inner_proof','search')}))
        gr=groups();by={}
        for (label,k),pairs in gr.items():
            b,a=map(list,zip(*pairs))
            coeff=np.bincount(b,minlength=13)/len(a)-np.bincount(a,minlength=13)/len(a)
            delta=yy[:,b]-yy[:,a];diff=wins[:,b]-wins[:,a]
            by[label,k]=coeff
            ds=delta[m];bad=ds[ds<0]
            row=dict(room=g,training=label,contrast=k,entries=m.sum(),ancestors=len(set(seeds[m])),pairs=ds.size,
                Y=mean(delta),win_pp=mean(diff)*100,**interval(coeff),rescues=(diff[m]>0).sum(),failures=(diff[m]<0).sum(),
                **{t:mean(arr(t)[:,b]-arr(t)[:,a]) for t in ('potions','fairy','lizard')},same=(ds==0).sum(),
                worse=len(bad),mean_worse=bad.mean() if len(bad) else 0,q05=np.quantile(ds,.05),worst=ds.min(),
                lower10=(ds<=-10).sum(),upper10=(ds>=10).sum())
            rows.append(row)
        for label,k in by:
            if k!='TD-MC@160':continue
            c=by[label,k]-by[label,'TD-MC@40']
            rows.append(dict(room=g,training=label,contrast='interaction',entries=m.sum(),ancestors=len(set(seeds[m])),
                       Y=mean(yy@c),win_pp=100*mean(wins@c),**interval(c)))
    return rows,vers,rates
def main():
    guard(late=True)
    played=read(R/'played.json');fr=obj(open_pin(played['frozen']))
    assert len(played['raw'])==len(fr['entries'])
    with ProcessPoolExecutor(4) as pool:
        data=[]
        for j,d in enumerate(pool.map(read_one,played['raw']),1):
            data.append(d)
            if j%128==0:print('ledger',j,flush=True)
    assert [(q[0]['seed'],q[0]['room']) for q in data]==[(v['seed'],v['room']) for v in fr['entries']]
    rows,vers,rates=analyze(data)
    proof=dict(played=pin(R/'played.json'),rows=sum(data,[]))
    stable(R/'ledger.json.gz',proof)
    table('contrasts.csv',rows);table('rates.csv',rates);table('versions.csv',vers)
    emit('trial.json',dict(ledger=pin(R/'ledger.json.gz'),frozen=played['frozen'],seconds=played['seconds'],
         roots=len(data),workers=played['workers'],verified_per_s=len(data)*13/played['seconds']))
    print([v for v in rows if v['room']=='balanced' and v['training']=='all' and v['contrast']=='TD-MC'],flush=True)
if __name__=='__main__':main()
