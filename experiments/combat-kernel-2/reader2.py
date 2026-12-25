"""Cold reconstruction from the per-entry FULL files. No engine or producer imports."""
import sys,os,statistics,math
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat-kernel-1'))
from cold25 import load,digest,verify,eq,W,orjson,gzip,np,csv,io,collections,time,hashlib
K=W/'sts2-assets/experiment-logs/combat-kernel-2/run01'
D=K.parents[1]/'combat-deep-lethal-1/run01'
assert __debug__
def raw(x):return orjson.dumps(x,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def sig(x):return hashlib.sha256(raw(x)).hexdigest()
def save(f,x):
    assert K in f.resolve().parents and not (K/'closed.json').exists()
    if not isinstance(x,bytes):x=raw(x)
    if f.suffix=='.gz':x=gzip.compress(x,compresslevel=3,mtime=0)
    with f.open('xb')as out:out.write(x)
    return digest(f)
def flat(items):
    b=io.StringIO();c=csv.DictWriter(b,fieldnames=items[0].keys(),lineterminator='\n')
    c.writeheader();c.writerows(items)
    return b.getvalue().encode()
def core(q):
    if type(q)==dict:return {k:core(v)for k,v in q.items()if k not in ('hv','micro','time','timing','ns','audit2') and not k.endswith(('_us','_ns','_s'))}
    return [core(z)for z in q]if type(q)==list else q
def equivalent(a,b):
    eq(a,b)
    for v,w in zip(a['world']['search_log'],b['world']['search_log'],strict=True):
        assert core(v.get('nplan'))==core(w.get('nplan'))
def strata(records,arms):
    cut=np.percentile([z['RC']['native']for z in records],90)
    out=collections.defaultdict(list)
    for i,z in enumerate(records):
        meta=z['_'];c=meta['cell'];j,h=c.split('/')
        groups=['all',c,'act'+j,h,'heavy'if z['RC']['native']>=cut else 'body','block'+str(i//32)]
        if meta['type']:groups.append(meta['type'])
        for a in arms:
            if a!='RC':groups.append(a+(' first' if z[a]['order']<z['RC']['order']else ' after'))
        for g in groups:out[g].append(z)
    return cut,out
def table(rows,arms):
    res={}
    for a in arms:
        keys=list(rows[0][a])
        val=np.array([[z[a][k]for k in keys]for z in rows],dtype=float)
        res[a]=dict(zip(keys,np.vstack([val.sum(0),np.percentile(val,[50,95],axis=0),val.max(0)]).T.tolist()))
    return res
def intervals(rows,arms):
    clusters=sorted({z['_']['donor']for z in rows})
    x=np.zeros((len(clusters),len(arms),4));wt=np.zeros((len(clusters),1,1))
    for z in rows:
        j=clusters.index(z['_']['donor']);wt[j]+=1
        for a,k in enumerate(arms):x[j,a]+=[z[k][v] for v in ('cpu','proposal','cycles','generation')]
    rnd=np.random.default_rng(25122502)
    sample=x[rnd.integers(0,len(x),size=(5000,len(x)))].sum(1)
    totals=x.sum(0);equal=(x/wt).sum(0)
    out={}
    for a,k in enumerate(arms):
        for b,h in enumerate(arms):
            if a<=b:continue
            assert np.all(sample[:,b]>0)
            out[k+'/'+h]=np.vstack([totals[a]/totals[b],np.percentile(sample[:,a]/sample[:,b],[2.5,97.5],axis=0),equal[a]/equal[b]]).tolist()
    return out
def check_clock(v,z,k):
    verify(v,z);w=v['world'];logs=w['search_log'];p=w['por']
    assert p['cap']==(192 if k=='P'else 2816)
    assert z['generation']==sum(q['generation_ns']for q in logs)
    assert z['cycles']==sum(q['proposer'][1]for q in logs)
    assert z['wall']==v['wall']and z['total']==v['cpu'] and z['service']==v.get('service_s',v['wall'])
    assert z['times']==[sum(y)for y in zip(*(x[1]for x in p['roots']))]
    y=z.copy();y.pop('lanes');y.pop('h')
    y.update(zip(('init','restore_node','advance','free','lookup','other','contest','queue'),y.pop('times')))
    y.update(zip(('cwall','forward','calls'),y.pop('c_ns')))
    y.update(prefix=w.get('profile1',{}).get('prefix_ns',0),overhead=y['total']-y['cpu'],tail_wall=y['service']-y['wall'])
    return y
def analyze(tag,write=True):
    t=time.perf_counter();p=K/tag;s=load(p/'start.json');e=load(p/'done.json');arms=s['arms']
    cut=s['mode']=='cut';assert e['start']==digest(p/'start.json')and s['code']==digest(HERE/'measure2.py')
    o=load(K/'open.json')
    for name,key in [('pilot','pilots'),('hold','hold')]:assert digest(K/(name+'.gz'))==o[key]
    cuts=load(K/'cuts.gz');assert digest(K/'cuts.gz')==load(K/'anchors/pass.json')['manifest']
    rows=([c['r']for c in cuts]if cut else load(K/(s['role']+'.gz')))[:s['n']]
    assert sig(rows)==s['roster'] and s['n']==len(rows)
    if s['role']=='hold':
        lock=load(K/'lock.json');assert digest(K/'lock.json')==(K/'lock.sha').read_text().strip()
        assert lock['binary']==s['version'] and lock['n']==len(rows)and lock['arms'].split(',')==arms and lock['workers']==s['workers']
        assert lock['tier_and_ordered_manifest_hash']['ordered']==sig(rows)
        assert not ({r['world_key']for r in rows}&set(o['exposure']['dev']))
        assert len({r['entry_key']for r in rows})==len(rows)
        assert sorted(collections.Counter((r['act'],r['room'])for r in rows).values())==[len(rows)//8]*8
    meta=load(D/'open.json')['groups'];excluded=set()
    for key in ('whole','eligible'):
        f=D/(key+'.gz');assert digest(f)==meta[key][0];excluded.update(r['world_key']for r in load(f))
    assert not (excluded&{r['world_key']for r in rows})
    ctr=collections.Counter();files={}
    for m,check in e['files'].items():
        f=p/'parts'/(m+'.gz');assert digest(f)==check
        part=load(f);assert part['start']==e['start']
        for i,h in part['rows']:
            assert rows[i]['world_key']==m and i not in files;files[i]=h
    assert sorted(files)==list(range(len(rows)))
    records=[];details=[];hot=[];chains=[];unresolved=[];matches=0;statuses=collections.Counter()
    for i,r in enumerate(rows):
        m=r['world_key'];f=p/'data'/f'{i}.gz';assert digest(f)==files[i]
        obj=load(f);assert i==obj['i'] and obj['r']==r and obj['line']==(cuts[i]['line']if cut else [])
        idx=ctr[m]+int(sig(['K2-order',m])[:8],16)%len(arms);ctr[m]+=1
        assert idx==s['position'][i]
        ref=next(v for _,a,_,v in obj['trials']if a=='RC')
        if cut:
            c=cuts[i];path=K/'anchors/cuts'/f"{c['i']}-{c['n']}.gz";assert digest(path)==c['rc']
            equivalent(load(path),ref)
        info=dict(i=i,donor=m,cell=r['act']+'/'+r['room'],type=('mid' if obj['line'] else 'start') if cut else '')
        collected={a:[]for a in arms};baselineP=None
        expected=[]
        for rep in range(s['rounds']):
            off=(idx+rep)%len(arms);order=arms[off:]+arms[:off]
            if idx//len(arms)%2:order.reverse()
            expected.extend((rep,a)for a in (order+order[::-1] if cut else order))
        for j,((rep,a,z,v),key)in enumerate(zip(obj['trials'],expected,strict=True)):
            assert (rep,a)==key
            y=check_clock(v,z,a);y['order']=j%len(arms)
            if cut:assert obj['line']==v['world']['tape']
            elif not v['verified']:unresolved.append([i,a,v['status']])
            statuses[a+'/'+v['world']['status']]+=1
            if a!='P':
                if v is not ref:equivalent(ref,v);matches+=1
            elif baselineP is None:baselineP=v
            else:equivalent(baselineP,v)
            if a=='H':
                for q in v['world']['search_log']:
                    hv=q['nplan']['hv'];u=hv['counts']
                    assert u[8]+u[9]==q['stats']['steps']and u[2]==u[4]+u[5]and sum(hv['segments'])==u[2]
                    hot.append(u);chains.append(hv['segments'])
            collected[a].append(y)
            details.append(dict(**info,rep=rep,seq=j,arm=a,**y))
        records.append({'_':info,**{a:{k:statistics.fmean(y[k]for y in ys)for k in ys[0]}for a,ys in collected.items()}})
    threshold,groups=strata(records,arms)
    warm=[load(b)['seconds']for b in (p/'warm').glob('*.json')]
    out=dict(n=len(rows),groups=len(ctr),matches=matches,status=statuses,unresolved=unresolved,read=digest(Path(__file__)),done=digest(p/'done.json'),count=len(details),warm=warm,seconds=e['seconds'],
        heavy=threshold,stats={g:dict(n=len(z),**table(z,arms))for g,z in groups.items()},intervals=intervals(records,arms),
        counts=np.sum(hot,axis=0).tolist(),segments=np.sum(chains,axis=0).tolist(),data_bytes=sum(b.stat().st_size for b in (p/'data').glob('*.gz')))
    content=flat(details)
    if write:
        out['audit_seconds']=time.perf_counter()-t
        out['details']=save(p/'details.csv.gz',content);save(p/'review.json',out)
    else:
        old=load(p/'review.json')
        assert out=={k:v for k,v in old.items()if k not in ('audit_seconds','details')}
        assert old['details']==digest(p/'details.csv.gz')and gzip.decompress((p/'details.csv.gz').read_bytes())==content
    print(tag,len(rows),len(details),len(unresolved),round(time.perf_counter()-t,2),{a:[out['stats']['all'][a][k][0]/1e9 for k in ('cpu','proposal')]for a in arms},flush=True)
if __name__=='__main__':
    for tag in sys.argv[1:]:analyze(tag.lstrip('='),not tag.startswith('='))
