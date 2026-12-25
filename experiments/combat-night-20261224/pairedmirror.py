"""Recompute seven fixed-combat quantities, source/room slices and published CIs
from matrix rows. Deliberately independent of panelstats and the policy host."""
from nbase import *
from ncp import csvtext
import math,csv
import numpy as np
def assert_equal(a,b):
    assert math.isclose(a,b,abs_tol=2e-10,rel_tol=2e-11),(a,b)
def readcache(p):
    v=read(p/'verified.json');assert v['done']==fh(p/'done.gz')and v['results']==fh(p/'matrix.gz')
    spec=read(p/'spec.json');m=read(p/'done.gz');assert m['spec']==fh(p/'spec.json')
    entries=defaultdict(dict)
    for q in read(p/'matrix.gz'):
        assert q['arm']not in entries[q['rank']]
        entries[q['rank']][q['arm']]=q
    assert sorted(entries)==list(range(1,spec['count']+1))
    assert all(set(spec['arms'])==set(x)for x in entries.values())
    assert len(entries)==v['entries']
    return entries,spec
def replicate(people,v,delta,book,seed,draws):
    # Rows are first aggregated for each donor and cell. Rebuild the bootstrap
    # independently in chunks of 61, sampling whole donor identities.
    ns=sorted(set(people));f={u:i for i,u in enumerate(ns)}
    cells=sorted(set(v));n=len(ns)
    assert len(cells)==8 and book['donors']==n and book['n']==len(people)
    h=np.zeros((n,8));y=np.zeros_like(h)
    for m,c,hp in zip(people,v,delta,strict=True):
        i,j=f[m],cells.index(c);h[i,j]+=1;y[i,j]+=hp
    ratio=y.sum(axis=1)/h.sum(axis=1)
    assert_equal(book['world']['hp'],float(ratio.mean()))
    assert_equal(book['main']['hp'],float(np.mean(y.sum(0)/h.sum(0))))
    out=defaultdict(list);lost=0
    rs=np.random.default_rng(seed)
    keys=2**np.arange(8)
    for a in range(0,draws,61):
        ix=rs.integers(0,n,size=(min(draws-a,61),n))
        weights=np.asarray([np.bincount(ix0,minlength=n) for ix0 in ix],dtype=np.float64)
        a1,a2=weights@y,weights@h
        good=a2.min(axis=1)>0;lost+=int((~good).sum())
        out['main'].extend((a1[good]/a2[good]).mean(axis=1).tolist())
        out['world'].extend(np.mean(ratio[ix],axis=1).tolist())
        for j,name in enumerate(cells):
            ok=a2[:,j]>0;out[name].extend((a1[ok,j]/a2[ok,j]).tolist())
    assert lost==book['main_empty']
    def quant(a,p):
        j=(len(a)-1)*p;u=int(j)
        return a[u]+(a[min(u+1,len(a)-1)]-a[u])*(j-u)
    for k in out:
        data=sorted(out[k]);expected=book['intervals'][k]['hp']
        for y0,prob in zip(expected,[.025,.975]):assert_equal(y0,quant(data,prob))
def parity(a,b,base,test):
    if not ((base=='W'and test in ('N2816m7','N2816m19'))or(base=='P'and test in ('N192m7','N192m19'))):return 0
    fields=['master','seed','entry','loss','end','drink','win','steps','crows','ccalls','decisions','actions','b','c','d','tape','trace','boundary']
    assert all(a[key]==b[key]for key in fields),(a['rank'],[k for k in fields if a[k]!=b[k]])
    return 1
def review(tag):
    p=T/'fixed'/tag;rows,spec=readcache(p);stats=read(p/'paired/main.json')
    assert stats['inputs']==fh(p/'verified.json')and spec['count']%8==0
    pairs=list(csv.DictReader((p/'paired/slices.csv').open(encoding='utf-8-sig')))
    samples={};meter=[]
    for item,d in stats['scores'].items():
        u,v=item.split('-')
        obs=d['summary'];proof=Counter();hp=defaultdict(list);win=defaultdict(list);pot=defaultdict(list)
        clusters=[];cs=[];dx=[];same=0;compute=defaultdict(Counter)
        for r,a in sorted(rows.items()):
            left,right=a[u],a[v]
            assert left['entry']==right['entry']and left['master']==right['master'] and left['entry_hp']==right['entry_hp']
            if not left['full'] or not right['full']:
                proof['omitted']+=1;continue
            full=parity(left,right,u,v);same+=full
            gain=(right['end'] if right['win']else 0)-(left['end']if left['win']else 0)
            assert gain==left['loss']-right['loss']
            change=right['win']-left['win']
            drink=left['drink']-right['drink']
            keys=['all','cell/'+left['cell'],'source/'+left['origin'],'enc/'+left['cell']+'/'+left['enc'],
                'donor/'+left['origin']+('/survived'if left['donor_win']else'/last_death'),
                'stage/'+left['cell'][0],'policy/'+left['origin']+'/'+left['stratum'],'first'if right['order']==0 else'later']
            for k in keys:hp[k].append(gain);win[k].append(change);pot[k].append(drink)
            clusters.append(left['master']);cs.append(left['cell']);dx.append(gain)
            if left['origin_run']==right['origin_run']:
                buckets=['same_job','inherited' if left['origin_run']!=tag else 'fresh',
                         'earlier' if left['order']<right['order']else'later']
            else:buckets=['different_job']
            for k in buckets:
                compute[k].update(dict(rows=1,ref=left['cost'],new=right['cost'],worker_ref=left['cpu'],worker_new=right['cpu'],
                    same=left['tape']==right['tape'],ref_restore=left['restore'][1],test_restore=right['restore'][1]))
        count=0
        for rec in pairs:
            if rec['base']!=u or rec['test']!=v:continue
            k=rec['group'];n=len(hp[k]);assert int(rec['n'])==n and n
            for quantity,vals in [('hp',hp[k]),('rescued_net',win[k]),('saved_potions',pot[k])]:
                assert_equal(sum(vals)/n,float(rec[quantity]))
            assert int(rec['plus'])==win[k].count(1)and int(rec['minus'])==win[k].count(-1)
            assert sum(hp[k])==int(rec['sum_HP'])
            count+=1
        assert count==len(hp)
        assert proof['omitted']==len(d['missing'])==spec['count']-len(clusters)
        assert obs['seed']==241225+spec['count']
        replicate(clusters,cs,dx,obs,obs['seed'],obs['draws'])
        for key,c in sorted(compute.items()):
            meter.append(dict(study=tag,base=u,test=v,order=key,**c,
                     policy_ratio=c['new']/c['ref']if c['ref']else None,
                     worker_ratio=c['worker_new']/c['worker_ref']if c['worker_ref']else None))
        samples[item]=dict(same_full_trace=same,main=obs['main']['hp'],interval=obs['intervals']['main']['hp'],
            rescue=win['all'].count(1),dropped=win['all'].count(-1),n=len(clusters),missing=proof['omitted'],groups=count)
        print(tag,item,round(obs['main']['hp'],4),same,flush=True)
    rates=put(p/'paired/ordering.csv',csvtext(meter))
    put(p/'paired/independent.json',dict(reader=fh(Path(__file__)),inputs=fh(p/'paired/main.json'),stats=samples,billing=rates))
if __name__=='__main__':
    for name in sys.argv[1:]:review(name)
