"""Tabulate C shadow results by original lane, menu type, batch size and case.
Unrounded numerical changes block any unqualified substitution."""
from nbase import *
from ncp import csvtext
import csv
from statistics import fmean
def roll(tag):
    p=T/'cprobe'/tag
    d=read(p/'done.gz');cfg=read(p/'lock.json')
    assert d['spec']==fh(p/'lock.json')and cfg['code']==fh(H/'c_probe.py')
    assert cfg['source']==fh(T/'fixed/f4/verified.json')
    prices=[];batch=[];grid=[];groups=defaultdict(list);prefix=defaultdict(list);receipts=set()
    checked=Counter();arms=Counter();peak=defaultdict(dict);episodes=Counter()
    for m,path,h,c in d['files']:
        assert fh(p/path)==h
        x=read(p/path);assert x['counts']==c
        for key in x['keys']:
            assert key not in receipts
            receipts.add(key)
        checked.update(c)
        assert len(x['rows'])==c['forwards']
        for row in x['rows']:
            n=row['rows'];assert n==row['row']==row['dims'][0]
            assert row['valid']<=row['capacity'] and row['hit' if 'hit'in row else 'hits']<=row['checked']
            assert not row['errors']['repeated']['bits']
            arm=row['arm'];lane=row['lane'];episodes[arm,row['rank']]+=n
            for filt in ('all',row['channel'],'lane/'+lane,'batch/'+next(str(s)for s in [1,4,8,16,32,64,128,256,512,1024,4096]if n<=s)):
                groups[arm,filt].append(row)
            visits=defaultdict(list)
            for q,name,dt,err in row['nested']:
                assert 0<q<=n
                visits[name].append((q,dt,err))
            for name,values in visits.items():
                prev=0;t0=0
                for q,t,err in sorted(values):
                    if q in (1,4,8,16,32,64,128)or q==n:
                        where=(arm,name,prev if prev in (1,4,8,16,32,64,128)else -1,q if q in(1,4,8,16,32,64,128)else -1)
                        prefix[where].append((t,q,t-t0,q-prev,err))
                    prev=q;t0=t
    src=T/'fixed/f4'
    controls=[r for r in read(src/'matrix.gz')if r['key']in receipts]
    assert len(controls)==2*cfg['n']==len(receipts)
    assert checked['decisions']==sum(r['decisions']for r in controls)
    assert checked['rows']==sum(r['crows']for r in controls)
    assert checked['forwards']==sum(r['ccalls']for r in controls)
    assert all(episodes[r['arm'],r['rank']]==r['crows']for r in controls)
    def frac(x,y):return x/y if y else None
    for (arm,filt),rows in sorted(groups.items()):
        sums=Counter()
        for q in rows:
            for k in ['row','checked','hits','valid','capacity','same_root','same_turn','same_fight',
                        'unit_root','unit_turn','unit_fight','encoding','runtime']:
                sums[k]+=q[k]
        v=sums
        batch.append(dict(arm=arm,segment=filt,menus=len(rows),**dict(v),valid_fraction=frac(v['valid'],v['capacity']),
              row_hit=frac(v['hits'],v['checked']),**{x+'_ratio':frac(v[x],v['valid']if x.startswith('unit')else v['row'])
              for x in ['unit_root','unit_turn','unit_fight','same_root','same_turn','same_fight']}))
        for key in ('repeated','entity','same_row'):
            r=Counter();diff=0.;counts=Counter();den=baseline=tcpu=0
            for x in rows:
                z=x['errors'][key]
                r.update(z);diff=max(diff,z['max_abs']);counts.update(affected=z['bits']>0)
                den+=x['clock'][key]['ns'];baseline+=x['clock']['repeated']['ns'];tcpu+=x['clock'][key]['cpu']
            a=dict(arm=arm,segment=filt,test=key,menus=len(rows),rows=v['row'],forward_ms=den/2e6,
                trial_cpu_ms=tcpu/2e6,wall_ratio=frac(den,baseline),saved_ms=(baseline-den)/2e6,
                per_menu_us=den/(2000*len(rows)),bits=r['bits'],changed=r['changed'],affected=counts['affected'],
                max_abs=diff,pair_order=r['order'],full_order=r['all_order'],top_live=r['top'],top=r['full_top'],band=r['gap'])
            if filt=='all':print(arm,key,v['row'],*(round(a[n],7)for n in ('wall_ratio','bits','changed','max_abs','top','pair_order','band')))
            prices.append(a)
    for key,visits in sorted(prefix.items()):
        a,b,prev,n=key
        grid.append(dict(arm=a,method=b,start=prev,end=n,samples=len(visits),wall_us=fmean(x[0]for x in visits)/1e3,
           rows=fmean(x[1]for x in visits),marginal_us=sum(x[2]for x in visits)/sum(x[3]for x in visits)/1e3,max_diff=max(x[4]for x in visits)))
    index={}
    for name,g in [('C-INPUT',batch),('C-SHADOW',prices),('C-PREFIX',grid)]:index[name]=put(D/(name+'.csv'),csvtext(g))
    proof=put(D/'C-SHADOW.json',dict(checked=checked,tables=index,tag=tag,stamp=fh(p/'done.gz'),inputs=len(receipts),
        reader=fh(Path(__file__)),contract=cfg,prices=d['bill'],status='diagnostic only, never sent to real policy. A different shape can alter raw bits.'))
    print(checked,proof)
if __name__=='__main__':roll(sys.argv[1])
