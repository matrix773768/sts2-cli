"""Post-run audit tables built without the launcher."""
from cold25 import *
from metrics25 import table
from collections import Counter, defaultdict
def extra(dest):
    lock=load(T/'lock.json')
    for f,h in lock['files'].items():assert digest(H/f)==h
    pinned=load(T/'open.json');assert pinned['pilots']==digest(T/'pilot.gz') and pinned['hold']==digest(T/'hold.gz')
    assert not {v['world_key']for v in load(T/'hold.gz')}&{v['world_key']for v in load(T/'pilot.gz')}
    rows=[];years=[];counts={};bins=defaultdict(Counter);suspect=Counter()
    stages=('cuts','poolcuts','pilotfight','devfast')+(('held',)if lock['n']else ())
    for tag in stages:
        folder=T/tag; spec=load(folder/'start.json');review=load(folder/'review.json')
        assert digest(folder/'counts.gz')==review['table']
        data=list(csv.DictReader(io.StringIO(gzip.decompress((folder/'counts.gz').read_bytes()).decode())))
        for k in spec['arms']:
            sample=[q for q in data if q['arm']==k]
            desc=review['stats']['all/'+k]
            n=len(sample)
            def tot(col):return sum(float(x[col])for x in sample)
            def maximum(col):return max((int(x[col])for x in sample if x.get(col)),default='')
            assert n==spec['n']*(6 if spec['mode']=='cut'else 1)
            for key in ['native','cpu','proposal','candidates','crows','roots']:
                assert tot(key)==desc[key][0]
            rows.append([tag,k,n,tot('roots'),tot('moves'),tot('native'),tot('paths'),tot('candidates'),tot('bounds'),tot('conditional'),
                *[tot(a)/n/1e6 for a in ('cpu','total','proposal','generation','advance','branch','lookup','ordering','queue','free','contest','forward','pack')],
                tot('wall')*1e3/n,tot('service')*1e3/n,(tot('total')-tot('cpu'))/n/1e6,maximum('host_peak'),maximum('native_peak')])
            if spec['mode']=='cut':
                for j in range(3):
                    u=[x for x in sample if int(x['rep'])==j]
                    years.append([tag,k,j,len(u),*[np.mean([float(v[x])for v in u])/1e6 for x in ('cpu','proposal','generation','advance','branch')]])
        if tag not in ('cuts','poolcuts'):continue
        for m,h in load(folder/'done.json')['files'].items():
            f=folder/'parts'/(m+'.gz');assert digest(f)==h
            for item in load(f)['rows']:
                a=item['receipts']['N'];z=a['world']['search_log'][0];pub=z['submission']['public'];s=z['stats']
                if tag=='cuts':
                    for label,value in (('multiple',sum(e['hp']>0 for e in pub['board']['enemies'])>1),('pending',s['pending_visits']>0),
                        ('known_draw',s['known_draws']>0),('unknown_draw',s['unknown_draw']>0),('chance',s['chance']>0),
                        ('budget_exhausted',s['budget_frontiers']>0),('terminal',s['terminal']>0),('empty',z['count']==0),
                        ('fallback',not z['has_reference']),('hard','co'in z),('all',True)):
                        if not value:continue
                        for j,k,y in item['samples']:
                            b=bins[label,k]
                            b.update({'runs':1,**{q:y[q]for q in ('cpu','proposal','native','paths','candidates')}})
                for k,a in item['receipts'].items():
                    w=a['world'];z=w['search_log'][0];s=z['stats'];r=a['result']
                    c=counts.setdefault((tag,k),Counter())
                    c.update(w['profile1'])
                    c.update({'queries':r['queries'],'leads':1,'queued':len(z['submission']['committed']),
                         'parents_with_alternatives':int(z['count']>=2),'attempts':s['attempts'],'root_tried':s['root_tried'],
                         'pending_visits':s['pending_visits'],'invalid':s['invalid'],'steps':s['steps'],'new':z['count'],
                         'duplicates':s['duplicates'],'paths_over_cap':s['budget_frontiers'],'known_draws':s['known_draws'],
                         'actual_moves':len(w['tape'])})
                    c.update({'stop_'+v:j for v,j in s['stops'].items()})
                    c.update(dict(zip(['registry_rows','registry_tests','registry_states','registry_groups'],z.get('nplan',{}).get('lookup',[]))))
                    for i,col in enumerate(w['por']['paid']):c[f'paid_{i}']=col[0]
    table(dest/'layers.csv',['stage','arm','observations','roots','moves','native','attempts','candidates','chance','conditional',
        'strategy_ms','total_cpu_ms','proposal_ms','gen_wall_ms','advance_ms','branch_ms','lookup_ms','order_ms','queue_ms','por_compare_ms',
        'contest_ms','forward_ms','scorer_other_ms','wall_ms','service_ms','outside_strategy_cpu_ms','peak_host_B','peak_native_B'],rows)
    table(dest/'rounds.csv',['stage','arm','round','observations','strategy_ms','proposal_ms','gen_wall_ms','advance_ms','branch_ms'],years)
    table(dest/'cuts-final-pass.csv',['stage','arm','item','total'],[[t,k,x,v]for (t,k),q in counts.items()for x,v in sorted(q.items())])
    table(dest/'risk.csv',['group','arm','roots','decision_cpu_ratio_vs_N','proposal_ratio_vs_N','native','paths','candidates'],
      [[g,k,q['runs']//6,q['cpu']/bins[g,'N']['cpu'],q['proposal']/bins[g,'N']['proposal'],*[q[a]//6 for a in ('native','paths','candidates')]]for (g,k),q in sorted(bins.items())])
    builds={k:load(T/'build'/k/'meta.json')for k in ('fast','audit','heap')}
    for k,q in builds.items():
        assert q['binary']['sha256']==digest(T/'build'/k/'kernel.exe')
        for rel,h in q['modified'].items():assert digest(T/'build'/k/'source'/rel)==h
    (dest/'builds.json').write_bytes(orjson.dumps({k:{j:q[j]for j in ('compiler','binary','modified','args','profile')}for k,q in builds.items()},option=orjson.OPT_INDENT_2))
    prior=T/'replay/initial-reader.py'
    assert digest(prior if prior.is_file() else H/'cold25.py')==load(T/'replay/review.json')['reader']
    assert not list(T.glob('*/incident/*.gz'))
    print('tables checked',len(rows),len(counts))
if __name__=='__main__':extra(Path(sys.argv[1]))
