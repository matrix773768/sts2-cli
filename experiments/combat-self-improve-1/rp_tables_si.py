"""Accounting for actual production, strict opportunities, training samples, state continuity and elapsed costs."""
from rp_stats_si import *
from learn_si import nn,producer,lineage,order,preceding,hydrate,fingerprint
from rp_lock_si import jobs
def draws(p,g,name,rows,raw,source,blocks,seed):
    prev=preceding('main',g,name[0] if g>1 else 'F',seed)
    tr=done('main',g);grad=read(p/'gradient.json');v=grad['chains'][name]
    assert v['ref']==tr['final'][name]['ref'] and v['producer']==source
    steps=plan()['steps_per_gen'];seq=[];freq=[];init=load(tr['plan'])
    assert load(init['proof'])['proof'][source]==pin(p/(source+'.json.gz'))
    cs=[r['C'] for r in raw];n=sum(cs)
    offset=np.cumsum([0]+cs)
    for ref in tr['blocks']:
        u=load(ref)
        if u['name']!=name:continue
        assert u['source']==prev and u['producer']==source and u['plan']==tr['plan']
        assert u['after']['step']==(g-1)*steps+256*(len(seq)+1)
        if prev==WEIGHT['ckpt']:assert u['before']['hash']==WEIGHT['hash']
        else:assert u['before']==nn.load_torch(prev)['stamp']
        prev=u['ref']
        with np.load(open_pin(u['data'])) as x:
            ix=x['draw'];freq.append(np.bincount(ix.ravel(),minlength=n));assert len(freq[-1])==n
            metric,=[k for k in grad['metrics'] if k['name']==name and k['step']==u['after']['step']]
            assert metric['digest']==nn.digest(ix)
            b=x['target']
            blocks.append(dict(gen=g,name=name,producer=source,step=u['after']['step'],weight=u['after']['hash'],
                optimizer=u['after']['moments'],sampler=u['after']['sampler'],start=u['before']['hash'],dev_p0=u['dev'].get('balanced',''),
                target_p01=np.percentile(b,1),target_median=np.median(b),target_p99=np.percentile(b,99),target_min=b.min(),
                target_max=b.max(),loss=metric['loss'],mean=metric['mean_target'],sd=metric['sd'],negative=metric['negative'],
                grad=metric['grad'],peak_norm=metric['peak_norm'],clipped=metric['clip'],cpu_n=metric['cpu'][0],
                cpu_max=metric['cpu'][1],fit_sec=u['wall'],repeat_sec=metric['seconds'],gpu_peak=u['peak'],block=ref['sha256']))
        seq.append(nn.digest(ix))
    assert len(seq)==steps//256 and prev==v['ref']
    hits=np.sum(freq,axis=0,dtype='i8')
    assert hits.sum()==steps*160 and nn.digest(hits)==v['count']
    return [hits[a:b] for a,b in zip(offset,offset[1:])]
def report(entries,raw,counts,g,a,s,producer0,usage,events):
    assert len(entries)==len(raw)==len(counts)
    for room in ['all',*TIERS]:
        for source in ['all','natural','open','persistent']:
            part=[(t,r,hits) for t,r,hits in zip(entries,raw,counts) if (room=='all' or t['room']==room) and (source=='all' or t['source']==source)]
            full=[(t,r,h) for t,r,h in part if r['status']=='FULL']
            n=len(full);assert n
            val=np.concatenate([h for t,r,h in full])
            draws=int(val.sum());ng=len(part)
            assert draws==ng*32
            cores=sum(r['seconds']+r['cold'] for t,r,h in full)/3600
            idx=dict(gen=g,arm=a,seed=s,producer=producer0,room=room,source=source)
            usage.append(dict(**idx,assigned=ng,full=n,unknown=ng-n,zero=sum(not r['C'] for t,r,h in full),C=len(val),
                fights_sampled=sum(int(h.sum()>0) for t,r,h in full),ancestors_sampled=len({t['env'] for t,r,h in full if h.sum()}),
                distinct_C=int((val>0).sum()),draws=draws,rate=draws/len(val),median=float(np.median(val)),p90=float(np.percentile(val,90)),
                p99=float(np.percentile(val,99)),maximum=int(val.max()),largest=max(int(h.sum()) for t,r,h in full)/draws,
                hp=fmean(r['Y'] for t,r,h in full),wins=sum(r['win'] for t,r,h in full),drinks=sum(r['potions'] for t,r,h in full),
                low=sum(r['low'] for t,r,h in full),cpu_hours=cores,det=sum(r['det'] for t,r,h in full),inner=sum(r['nested'] for t,r,h in full)))
            for mech in ['block','exhaust']:
                for kind in ['offered','played','strict','post']:
                    fights=c=sampled=used=0
                    for t,r,h in full:
                        if kind in ('played','offered'):flag=mech in r[kind]
                        elif kind=='strict':flag=any(z['tag']==mech and z['state']=='strict' for z in r['events'])
                        else:flag=bool(r['post'][mech])
                        if not flag:continue
                        fights+=1
                        v=h[r['post'][mech]] if kind=='post' else h
                        c+=len(v);sampled+=int((v>0).sum());used+=int(v.sum())
                    events.append(dict(**idx,mechanism=mech,criterion=kind,eligible=n,entries=fights,C=c,sampled_C=sampled,draws=used,
                         entries_per_core_hour=fights/cores,C_per_core_hour=c/cores,exposure_per_core_hour=used/cores))
def run():
    safe(True);rp_table12.RES=L
    usage=[];events=[];blocks=[];totals=[];unresolved=[];schedule=[]
    cfg=plan();alljobs=jobs()
    for g in range(1,cfg['g']+1):
        safe(True);p=path('main',g);q=path('dev',g);roots=order('main',g)
        assert len({t['env'] for t in roots})==cfg['n']
        assert read(p/'gradient.json')['source']==pin(p/'learn.json')
        cert=read(p/'certified.json');raw=load(read(p/'played.json')['raw']);sets={}
        for src,b in cert['proof'].items():
            x=load(b);sets[src]=x
            expect=WEIGHT['hash'] if src==W else nn.load_torch(sources('main',g)[src])['hash']
            for t,r,receipt in zip(roots,x,raw,strict=True):
                lineage(t,r,g,src,expect)
                assert receipt[src]==r['packet']
                if r['status']!='FULL':
                    v=load(r['faults'][-1])
                    reason=(v['stderr'] or v['error']).strip().splitlines()
                    summary=next((l.strip() for l in reason if 'collect.rs:' in l or 'Conditional' in l),'other')
                    unresolved.append(dict(gen=g,entry=t['entry'],source=t['source'],room=t['room'],enemy=t['enc'],producer=src,
                            error=summary.split('collect.rs:')[-1][:45],sha256=r['packet']['sha256']))
            totals.append(dict(gen=g,producer=src,entries=len(x),full=sum(v['status']=='FULL' for v in x),
                hash=expect,**cert['totals'][src]))
        for seed in seeds('main'):
            memo={}
            for a in 'FS':
                name=tag(a,g,seed);n=producer(a,g,seed)
                if name not in memo:memo[name]=draws(p,g,name,roots,sets[n],n,blocks,seed)
                report(roots,sets[n],memo[name],g,a,seed,n,usage,events)
            if g>1:
                f,s=[done('main',g)['final'][tag(a,g,seed)]['stamp'] for a in 'FS']
                assert f['sampler']==s['sampler'] and f['step']==s['step']
        jj=[x for x in alljobs if x['args'] in (['main',str(g)],['dev',str(g)]) or (x['module']=='rp_lock_si' and x['args']==[str(g)])]
        ad=read(sorted((p/'admission').glob('*.json'))[-1])
        assert ad['fit']
        schedule.append(dict(gen=g,start=ad['clock'],end=datetime.fromtimestamp(max(v['stop'] for v in jj),BEGIN.tzinfo).isoformat(),eta=ad['end'],
             min_free=min(t['free_bytes'] for v in jj for t in v['samples']),forecast_min_gb=ad['left_gb'],
             paid=cert['n'],logical=2*cfg['n']*cfg['seeds'],development=read(q/'arena.json')['n'],
             blocks=len(done('main',g)['blocks']),gpu=done('main',g)['gpu'],
             jobs_seconds=sum(v['stop']-v['start'] for v in jj),core_seconds=sum(v['cpu'] for v in jj)))
        print('summarized',g,flush=True)
    assert len(blocks)==cfg['physical_256_blocks']
    assert sum(v['entries'] for v in totals)==cfg['physical_train_fights']
    assert sum(v['assigned'] for v in usage if v['room']==v['source']=='all')==cfg['logical_fights']
    csvout('samples.csv',usage);csvout('strict.csv',events);csvout('blocks.csv',blocks)
    csvout('production.csv',totals);csvout('generations.csv',schedule)
    emit('exceptions.json',unresolved);emit('domains.json',read(Z/'domain.json'))
    print(len(unresolved),flush=True)
if __name__=='__main__':run()
