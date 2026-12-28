"""Reprice frozen DEV proposals under independent tickets and two explicit tails."""
from fruit import *
from time import perf_counter
TAPES='TREE2/fruit independent menu prices'
def receipt(x,rec,n,cfg,host):
    e=rec['evidence'];r,state=unpack_input(rec['input'])
    k=rec['id']
    assert k==sha(raw([rec['input'],e['incoming'],e['menu']]))[:24]
    assert e['menu']
    tickets=[number(TAPES,k,j)for j in range(n)]
    t=perf_counter()
    q=review(host,r,state,[f['commands']for f in e['menu']],cfg,tickets,7)
    for a,y in zip(q['A'],e['menu'],strict=True):
        assert a[0]==y['index']and a[1]==y['prepaid']
        assert abs(a[2]*.001-y['price0'])<1e-7,(x,k,a[:7],y)
        assert a[3:6]==[y['draw'],y['turn'],y['terminal']]
    bad=sorted(set(z[0]for z in q['Y'] if z[3]<0))
    return dict(offers=q['A'],labels=q['Y'],reuse=q['Y2'][0],detail=q.get('E',[]),
                time=perf_counter()-t,key=k,failed=bad,n=n,shifts=tickets)
def pilot():
    with service(READER)as h:
        for x in ['30210','21450','4658','27010','17986','5777']:
            z=get('fruit/samples/'+x+'.gz')
            rec=next((q for q in z['records']if q['evidence']['stratum']=='selected'),None)
            if rec is None:continue
            name=f'taste/tests/{x}.gz'
            if (OUT/name).exists():continue
            val=receipt(x,rec,8,limb(),h)
            assert not val['failed']
            print(x,len(val['offers']),val['reuse'],round(val['time'],2),flush=True)
            save(name,val)
def run(folder='fruit',dst='taste',n='32',workers='6'):
    rows=rootset();cfg=limb()
    src=get(folder+'/spec.json')
    n=int(n)
    assert src['keys']==[r['key']for r in rows] and src['cfg']==asdict(cfg)
    samples={r['rank']:pin(OUT/f'{folder}/samples/{r["rank"]}.gz')for r in rows}
    keep(dst+'/prices.json',dict(src=folder,manifest=pin(OUT/(folder+'/spec.json')),samples=samples,
        n=n,stream=TAPES,tag=READER,host=pin(executable(READER)),cfg=asdict(cfg),eligibility='all exported nonempty menus',
        outcomes='fixed whole action + independent G1 or repeated TREE2 from next boundary. Failed conditions masked across both receipts and all actions.'))
    order=[];ids=set()
    for x in samples:
        for rec in get(f'{folder}/samples/{x}.gz')['records']:
            if not rec['evidence']['menu']:continue
            assert rec['id'] not in ids
            ids.add(rec['id'])
            if not(OUT/f'{dst}/bill/{rec["id"]}.gz').exists():order.append((x,rec))
    # Circulate the larger menus first; order has no effect on salts.
    tasks=iter(sorted(order,key=lambda it:-len(it[1]['evidence']['menu'])))
    def work(i):
        with service(READER)as h:
            for x,rec in tasks:
                guard()
                val=receipt(x,rec,n,cfg,h)
                save(f'{dst}/bill/{rec["id"]}.gz',val)
                print(x,rec['evidence']['stratum'],val['reuse'],len(val['failed']),round(val['time'],1),flush=True)
    with ThreadPoolExecutor(int(workers))as pool:list(pool.map(work,range(int(workers))))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
