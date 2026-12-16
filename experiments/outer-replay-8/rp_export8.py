"""Compact release. Tables are rebuildable from the exported observations and locked choices."""
from rp_train8 import *
from rp_audit8 import AUDIT
from rp_pilot8 import evaluate,memo
from metrics8 import summarise,historical,bins,key
from metrics7 import write_csv
from rp_export7 import put
from collections import Counter

PRE=('targetA','targetB','pilotA','pilotB')
def phases():
    return list(PRE)+['train']+[g for g in list(fast(TEST)['units'])+['retest','cal_ext','pair_more'] if donefile(g).exists()]

def small(d):
    names='a k h key actor start opened end net won stage z pots tail n play verify wall cap after_max revive cache proof entry trace'.split()
    return {k:d[k] for k in names}

def release_part(g,closed):
    tasks=gettasks(g)
    assert closed['complete'] and closed['plan']==sig(tasks)
    blocks=[]
    costs=Counter()
    missing=[]
    for t in tasks:
        p=closed['refs'][sig(t)]
        d=fast(open_pin(p))
        if p['path'].endswith('missing'):
            missing.append(dict(t=t,**d))
            continue
        assert p==pin(paths(t)[1]) and d['t']==t and sig(config8(find(t['id']),t))==d['config']
        assert d['payload']==pin(paths(t)[0])
        costs.update(receipts=p['bytes'],payload=d['payload']['bytes'])
        rows=[]
        for v in d['rows']:
            costs.update(play=v['play'],verify=v['verify'],actions=v['n'],fights=1)
            rows.append(small(v))
        blocks.append(dict(t=t,rows=rows,pairs=d['pairs'],receipt=p['sha256'],payload=d['payload']['sha256'],
                           config=d['config']))
    sec=closed['finish']-closed['at']
    return blocks,dict(group=g,blocks=len(blocks),**dict(costs),wall=sec,scheduled=closed['n'],
        measured_dispatch_rate=closed['n']/sec,plan=closed['plan'],failures=len(missing),planned=len(plan8(g))),missing

def compress_training(db,data):
    rows=[]
    n=0
    for b in data['data']['train']:
        t=b['t']
        u=db[t['id']]
        for y,z in zip(b['N'],b['H'],strict=True):
            assert y['key']==z['key'] and y['actor']==z['actor']
            s=public8(assemble(u,t['moves'][y['a']]),'H')
            rows.append(dict(g=t['prior']['group'],row=n,seed=t['seed'],act=u['act'],region=u['region'],
                 id=t['id'],kind=u['kind'],origin=u['origin'],lineage=u['lineage'],enemy=t['enemy'],
                 a=y['a'],k=y['k'],key=y['key'],actor=y['actor'],N=y['net'],H=z['net'],state=sig(s),
                 receipt=b['receipt'],n_receipt=b['normal']['receipt'],uses=data['meta']['hits'][n]))
            n+=1
    assert n==len(set((r['state'],r['enemy'],r['key']) for r in rows))==data['meta']['rows']
    return rows

def export_setup():
    out=fast(LOCK)
    assert out['blind']==pin(TEST) and out['fit']==pin(FIT)
    fit=fast(FIT)
    assert fit['meta']['frozen']==pin(FROZEN)
    training=fast(FROZEN)
    p=fast(PACK)
    tasks=sum(fast(TEST)['units'].values(),[])+sum(p['units'].values(),[])
    db=catalog8(tasks)
    assert all(out['inputs'][k]==sig(db[k]) for k in out['inputs'])
    names={k:v['seed'] for k,v in db.items()}
    index=compress_training(db,training)
    states={r['state'] for r in index}
    known=[]
    for t in fast(TEST)['units']['confirm']+fast(TEST)['units']['late']:
        u=db[t['id']]
        for a,x in enumerate(t['moves']):
            val=sig(public8(assemble(u,x),'H'))
            if val in states:
                known.append(dict(id=t['id'],enemy=t['enemy'],a=a,state=val))
    put(OUT/'partition.json.gz',dict(plan=fast(PLAN),panel=p,blind=fast(TEST),overlap=known))
    put(OUT/'problems.json.gz',db)
    put(OUT/'lock.json.gz',out)
    put(OUT/'training.json.gz',fit)
    prefix=CACHE/'curve10'
    if (prefix/'selection.json.gz').exists():
        partial=fast(prefix/'corpus.json.gz')
        n=partial['meta']['rows']
        assert partial['data']['train']==training['data']['train'][:len(partial['data']['train'])]
        assert partial['data']['dev']==training['data']['dev'] and n<training['meta']['rows']
        put(OUT/'curve10.json.gz',dict(learning=fast(prefix/'selection.json.gz'),meta=partial['meta']))
    put(OUT/'corpus.json.gz',training)
    put(OUT/'index.json.gz',index)
    put(OUT/'gate.json.gz',fast(PASS))
    put(OUT/'engineering.json.gz',dict(accepted=fast(ENG/'accepted.json'),audit=fast(AUDIT/'engineering.json'),
         units=fast(DES/'units-plus.json'),smoke=fast(CACHE/'smoke.json'),backend=fast(JOB/ST8/'backend.json')))
    write_csv(OUT/'curve.csv',[dict(step=r['step'],seconds=r['elapsed'],arm=a,**dict.fromkeys(
        ['selected_hp','skips','groups','worlds','grad','mu_rmse','q_rmse','negative_variance','top_n','top_loss_share','death_loss_share']))|m
        for r in fit['curve'] for a,m in r['dev'].items()])
    write_csv(OUT/'cohorts.csv',list(bins(index,db)))
    sources=[]
    order=read(PLAN)
    for role,seeds in (order['old']|order['order']).items():
        for s in seeds:
            p=(LIB if role in order['order'] else SEVENTH/'library')/f'{s}.json.gz'
            info=fast(p)['summary'] if p.exists() else {}
            sources.append(dict(role=role,seed=s,status=info.get('status'),origin=info.get('origin'),
                eligible=info.get('eligible'),roots=info.get('root'),excluded=info.get('rejected'),file=info.get('ref'),
                technical=info.get('technical',False),lineage=info.get('lineage')))
    write_csv(OUT/'sources.csv',sources)
    dst=OUT/'models.npz'
    if not dst.exists():
        temp=dst.with_suffix('.stage')
        shutil.copyfile(open_pin(out['weights']),temp)
        temp.rename(dst)
    assert sha(dst)==out['weights']['sha256']
    print('inputs',len(db),len(states),'overlap',len(known),'rows',len(index),flush=True)

def sample_stats(g,blocks,catalog):
    rows=defaultdict(list)
    for b in blocks:
        u=catalog[b['t']['id']]
        for r in b['rows']:
            rows[u['region'],r['h']].append((r,u))
    for (reg,h),v in rows.items():
        labels=[r for r,u in v]
        tail=sorted(labels,key=lambda r:-r['net'])[:math.ceil(len(labels)*.01)]
        sq=max(1,sum(r['net']**2 for r in labels))
        yield dict(group=g,region=reg,protocol=h,n=len(v),worlds=len(set(u['seed'] for r,u in v)),
           menus=len(set(u['id'] for r,u in v)),cpu_play=sum(r['play'] for r in labels),cpu_proof=sum(r['verify'] for r in labels),
           actions=sum(r['n'] for r in labels),longest=max(r['n'] for r in labels),
           p99=float(np.quantile([r['n'] for r in labels],.99)),net=sum(r['net'] for r in labels),
           zeros=sum(r['net']==0 for r in labels),heals=sum(r['net']<0 for r in labels),
           deaths=sum(1-r['won'] for r in labels),death_q=sum(r['net']**2 for r in labels if not r['won'])/sq,
           tail_q=sum(r['net']**2 for r in tail)/sq,opened=sum(r['opened']!=r['start'] for r in labels),
           revival=sum(r['revive'] for r in labels),survived=sum(r['revive']*r['won'] for r in labels),
           cap_change=sum(r['after_max']!=r['start'] for r in labels),
           wuppy=sum(any(k=='Wuppy' for k,_,_ in u['start']['native_counters']) for r,u in v))

def export_obs():
    costs=[]
    unresolved=[]
    obs={}
    audits={}
    db=fast(OUT/'problems.json.gz')
    stats=[]
    for g in phases():
        f=donefile(g)
        audit=fast(AUDIT/(g+'.json.gz'))
        assert audit['lock']==pin(f)
        blocks,summary,missing=release_part(g,fast(f))
        assert summary['fights']==audit['total']['battles']
        if g!='train':
            obs[g]=blocks
        costs.append(summary)
        stats.extend(sample_stats(g,blocks,db))
        audits[g]=audit
        unresolved.extend(missing)
        print('export',g,len(blocks),len(missing),flush=True)
    if 'pair_more' in obs:
        from rp_pairs8 import read32,DEEP
        put(OUT/'pairs32.json.gz',fast(DEEP))
        write_csv(OUT/'interactions.csv',read32(obs,fast(LOCK)['rows'],db))
    if 'cal_ext' in obs:
        put(OUT/'extension.json.gz',fast(DES/'extend.json.gz'))
    if 'retest' in obs:
        from rp_retest8 import followup,EXTRA8
        spec=fast(EXTRA8)
        report=followup(obs,db,spec['cases'])
        put(OUT/'retest.json.gz',dict(design=spec,**report))
        if report['rechecked']:write_csv(OUT/'recheck.csv',report['rechecked'])
    put(OUT/'observations.json.gz',obs)
    put(OUT/'audit.json.gz',dict(ledger=audits,unresolved=unresolved))
    write_csv(OUT/'phases.csv',costs)
    write_csv(OUT/'protocols.csv',stats)

def tables():
    db=fast(OUT/'problems.json.gz')
    pl=fast(OUT/'partition.json.gz')
    obs=fast(OUT/'observations.json.gz')
    pred=fast(OUT/'lock.json.gz')['rows']
    tabs=summarise(obs,pred,db,{v['id'] for v in pl['overlap']})
    tabs['seven']=list(historical(pl['panel']['regression'],pred,obs))
    for k,rows in tabs.items():
        assert rows,k
        write_csv(OUT/(k+'.csv'),rows)
    print(next(r for r in tabs['paired'] if r['scope']=='all' and r['panel']=='confirm' and r['arm']=='V999' and r['control']=='V7'))
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    for a in sys.argv[1:]:
        {'setup':export_setup,'observations':export_obs,'tables':tables}[a]()
