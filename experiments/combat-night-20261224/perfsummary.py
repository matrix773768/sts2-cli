"""Reconstruct real qualification windows and matched blocks. No synthetic rates or cached timing."""
from nbase import *
from ncp import csvtext
from statistics import mean,median
ROOT=T/'perf'
def reconcile(labels=('r8p6','p16d','q16d','q8p6')):
    rules=read(ROOT/'lock/rules.json')
    assert rules['hashes']==[fh(H/f) for f in ('perf.py','nightjob.py')]
    meters={}
    for f in sorted((HOME/'meter').glob('perf-*.jsonl')):
        v=list(map(orjson.loads,f.read_bytes().splitlines()))
        k=v[0]['args'][1]
        assert v[-1]['drained'] and not v[-1]['active'] and k not in meters
        meters[k]=v
    full=[];parts=[];signatures={};groups={};sums=defaultdict(Counter)
    for lab,v in meters.items():
        if lab=='init':continue
        p=ROOT/lab;last=v[-1]
        if last['exit']:
            assert not list(p.glob('b*/TRAIN/release.json'))
            print('no publication',lab,len(list((p/'masks').glob('*.json'))))
            continue
        a=read(p/'audited.json');q=read(p/'done.json');plan=read(p/'schedule.json');n=plan['n'];mask=plan['p']
        assert q['workers']==n and q['p']==mask
        assert [r['q']for r in a['blocks']]==plan['sources']
        assert sorted(plan['topology'])==sorted(rules['host'])
        for j in range(n):
            z=read(p/f'masks/{j}.json');assert z['slot']==j and z['mask']==(255 if j<mask else 65535)
            assert z['procs'] and all(r[2]==z['mask']for r in z['procs'])
        pubs=[];sigset=[];cpu=0;accepted=0;wall=0;busy=[]
        for x,y in zip(q['results'],a['blocks'],strict=True):
            assert x['source']==y['q'] and y['pub']==x['publish']
            sigset.append([x['source']]+[y[k] for k in ['reverse','counts','units','quotes','audit_units','audit_quotes']])
            before=x['before'];after=x['after'];delta=after['t']-before['t']
            diff=[j-i for i,j in zip(before['busy'],after['busy'],strict=True)]
            prs=sum(diff[:8])/delta;ers=sum(diff[8:])/delta
            busy.append((prs,ers,delta))
            pubs.append((x['publish'],y['units']))
            accepted+=y['units'];cpu+=y['cpu_s'];wall+=y['wall_s']
            parts.append(dict(config=lab,**y,perf_cpu_s_per_s=prs,eff_cpu_s_per_s=ers,job_busy=y['cpu_s']/y['wall_s']))
        h=sig(sigset)
        assert signatures.setdefault(plan['kind'],h)==h
        stop=pubs[-1][0];minimum=None
        if stop>=120:
            # End at event + 120 or start at zero. Every plateau before a later release
            # is attained at a left boundary of this form, including the last window.
            minimum=min(sum(k for time1,k in pubs if left<time1<=left+120)for left in [0,stop-120]+[s for s,k in pubs if s<=stop-120])/120
        assert minimum==a['window'] and accepted==a['n'] and abs(a['warm']-accepted/wall)<1e-8
        tot=sum(t for p0,e0,t in busy)
        start=v[0]['t'];length=last['t']-start
        m=Counter(dict(qualified=accepted,warm=wall,continuous=stop,job=q['seconds'],cpu=cpu,job_cpu=q['cpu'],
                   supervisor=length,read=last['ioread'],write=last['write']))
        summary=dict(name=lab,stage=plan['kind'],n=n,p=mask,**dict(m),rate=a['warm'],cont_rate=a['continuous'],
            job_rate=a['job'],supervisor_rate=accepted/length,minimum=minimum,busy=cpu/wall,ms=1000*cpu/accepted,
            Pbusy=sum(i*t for i,j,t in busy)/tot,Ebusy=sum(j*t for i,j,t in busy)/tot,
            min_free=min(t['free']for t in v),min_ram=min(t['ram']for t in v),commit=max(t['jobPeakCommit']for t in v),
            net=q['net'],cold=q['cold'],tail=q['drain'],long_gap=max(y['t']-x['t']for x,y in zip(v,v[1:])),
            quote=a['totals']['quotes'],audit=a['totals']['audit'],identity=h,digest=fh(p/'audited.json'))
        full.append(summary)
        if lab in labels:
            group=f'{n}p{mask}';groups[lab]=group
            sums[group].update(m)
            print(lab,*[round(summary[key],3)for key in ['rate','job_rate','minimum','busy','ms','Pbusy','Ebusy','cold','tail']])
    assert list(groups)==list(labels) and list(groups.values())==['8p6','16p0','16p0','8p6']
    out={}
    for g,v in sums.items():
        out[g]=dict(totals=v,throughput=v['qualified']/v['warm'],job=v['qualified']/v['job'],supervisor=v['qualified']/v['supervisor'],
                    cpu_ms=1000*v['cpu']/v['qualified'],busy=v['cpu']/v['warm'])
    for code in ('b0','b1','b2','b3'):
        groups0=defaultdict(Counter)
        for p in parts:
            if p['config'] in groups and p['q']==code:
                g=groups[p['config']];groups0[g].update(dict(n=p['units'],t=p['wall_s']))
        for g,c in groups0.items():out[g][code]=c['n']/c['t']
    for k,v in out.items():print(k,{x:round(y,3) for x,y in v.items() if x!='totals'})
    put(D/'PERF.csv',csvtext(full));put(D/'BLOCKS.csv',csvtext(parts));put(D/'perf-paired.json',dict(pair=groups,rows=out,rules=rules))
if __name__=='__main__':reconcile(*( [sys.argv[1:]] if len(sys.argv)>1 else []))
