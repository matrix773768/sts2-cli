"""Group actual policy work and verified mechanism exposure. Use consistent denominators."""
from book8 import *
from metrics8 import COUNT,CLOCK,HITS
def fields(rows):
    names=list(dict.fromkeys(k for r in rows for k in r))
    return [{k:r.get(k,'')for k in names}for r in rows]
def stats():
    data=list(ledger());by=defaultdict(Counter);caps=[];mechanism=defaultdict(Counter)
    slow=[];gates=defaultdict(Counter);special=[]
    for r in data:
        c=r['cell']
        for a,x in r['arms'].items():
            if not x['full']:continue
            route=x['route'];w=Counter(x['stats']);n=x['whole'];cpu=x['cpu']
            seen=x['proof_time']
            if a=='T':
                gate=x['gate'][0]
                gates[c][gate]+=1
                live=x['mechanism']
                for family,levels in live['static'].items():
                    for t in set(levels):
                        for scope in ('All',c):mechanism[scope,'start',family,t][route]+=1
                for k,nr in live['events'].items():
                    event,kind=k.split('/',1)
                    for scope in ('All',c):
                        h=mechanism[scope,'observed',event,kind]
                        h[route]+=1;h['occurrences']+=nr
                if w['extra_actions']or w['sand_plays']or w['belt_uses']:
                    special.append(dict(slot=r['ident'],cell=c,enc=r['enc'],phase_actions=w['extra_actions'],phase_end=w['extra_turns'],
                                    escape_offers=w['sand_plays'],escape_depth=w['sand_more'],belt_offers=w['belt_uses']))
            for arm in ([a,'U']if a=='T'and c not in ('1Weak','1Normal')else[a]):
                for key in ['All',c]:
                    accum=by[key,arm,route]
                    accum.update(w)
                    accum.update(n=1,wall_ns=n,cpu_ns=cpu,proof_ns=seen,actions=x['steps'])
                    accum['ms_peak']=max(accum['ms_peak'],n/1e6)
                    accum['with_search']+=int(w['chance_search']>0)
                    accum['with_divergent']+=int(w['divergent']>0)
                    accum['with_open']+=int(w['redecide']>0)
            if route!='P':
                slow.append(dict(slot=r['ident'],donor=r['donor'],cell=c,enc=r['enc'],arm=a,route=route,hp=x['settled'],
                    ms=round(n/1e6,3),cpu=round(cpu/1e6,3),proof=round(seen/1e6,3),
                    ratio=clean(n/r['arms']['P']['whole'])if r['arms']['P']['full']else'',roots=w['roots'],menus=w['menu_n'],edges=w['edges'],
                    caps=w['cap_roots'],priority_ms=round(w['priority_ns']/1e6,3),play_ms=round(w['simulate_ns']/1e6,3),
                    reopen_ms=round(w['reopen_ns']/1e6,3),quote_ms=round(w['net_ns']/1e6,3),nn_calls=w['net_calls'],
                    phase_extras=w['extra_actions'],steps=x['steps']))
    covered=[]
    for (scope,status,k,kind),s in sorted(mechanism.items()):
        covered.append(dict(group=scope,exposure=status,event=k,object=kind,math=s['E58'],native=s['native'],
                            n=s['E58']+s['native'],events=s['occurrences']if status=='observed'else''))
    gate_rec=[dict(group=c,reason=r,n=n)for c,z in gates.items()for r,n in z.most_common()]
    perf=[];estimate=[];depth=[];triggers=[]
    for (g,a,route),c in sorted(by.items()):
        n=c['n'];double=c['multi'];meta=dict(group=g,arm=a,route=route,n=n)
        vals=meta|dict(online=round(c['wall_ns']/1e6/n,4),cpu=round(c['cpu_ns']/1e6/n,4),max_ms=round(c['ms_peak'],4),proof=round(c['proof_ns']/1e6/n,4))
        for k in ['strategy','observe','entry','restore','adapt','legal','validate','law','backup','order',*CLOCK,'priority','diagnose','net','belt']:
            vals[k+'_ms']=round(c[k+'_ns']/1e6/n,6)
        for k in ['actions','roots','multi','single','commit','menu_n','net_calls','nnue_miss','edges','states','shared','law_nodes','atoms','branches_raw',
                  'original_searches','original_steps','dfs','por','p_menus','combinations','aborted','bound_fuel','bound_size','bound_menus',
                  'cap_roots','full_width','chance_search','tree_multi','divergent','direct_multi','redecide','first_var','first_unique','later_var',
                  'later_unique','order_change','extra_actions','extra_turns','sand_plays','sand_more','belt_uses','selected','retained',*COUNT]:
            vals[k]=round(c[k]/n,5)
        perf.append(vals)
        if route=='P':continue
        ratio=lambda x,y:clean(x/y)if y else''
        for side in ('top','next'):
            prefix=side+'_'
            getn=lambda k:c[prefix+k]
            m=getn('queries')
            if not m:continue
            if route=='native':
                k=getn('samples')
                assert k==getn('death')+getn('win')+getn('no_term')
                qs=meta|dict(side=side,queries=m,samples=k)
                for label in [*HITS,'tail','no_term']:qs[label]=ratio(getn(label),k)
                for label in ('shallow_price','total_price'):qs[label]=ratio(getn(label),m)
                estimate.append(qs)
                for col,cap in [('first',8),('times',5),('depth',8)]:
                    assert sum(getn(col+str(j))for j in range(cap+1))==k
                    depth.append(meta|dict(side=side,axis=col,conditions=k)|{f'v{j}':ratio(getn(col+str(j)),k)if j<=cap else''for j in range(9)})
            else:
                vals=meta|dict(side=side,queries=m,samples='')
                for label in ['attack','heavy','phase','shuffle','events','turns','paid','future','policy','forced','term','fixed','group','pending']:
                    vals[label if label!='group'else'unopened']=ratio(getn(label),m)
                estimate.append(vals)
                for col in ('active','reach'):
                    depth.append(meta|dict(side=side,axis=col,conditions=m)|{f'v{j}':ratio(getn(col+str(j)),m)if j else''for j in range(9)})
        if c['selected']:
            for label,s in [('sel_',c['selected']),('omit_',c['retained'])]:
                triggers.append(meta|dict(side=label[:-1],trials=s,priority=ratio(c[label+'priority'],s))|{
                    k:ratio(c[label+'kind'+str(j)],s)for j,k in enumerate(['one_terminal','lethal','defence','life','growth','shuffle','heavy'])})
    tops=[]
    for c in CELLS:
        for a in ['T','K','R','D','U']:
            sub=[z for z in slow if z['cell']==c and z['arm']==a]
            if not sub:continue
            tops+=[dict(order='online',**r)for r in sorted(sub,key=lambda h:-h['ms'])[:4]]
            if any(z['ratio']!=''for z in sub):
                tops.append(dict(order='ratio',**max((z for z in sub if z['ratio']!=''),key=lambda z:z['ratio'])))
    publish('OBSERVED.csv',covered);publish('ADMISSION.csv',gate_rec)
    if special:publish('RESERVES.csv',special)
    publish('WORK.csv',perf);publish('SUCCESSORS.csv',fields(estimate));publish('DEPTH.csv',depth)
    publish('SLOW.csv',tops);publish('WINDOWS.csv',triggers)
    save('work/summary.json',dict(groups=[dict(group=k,arm=a,route=t,values=dict(x))for (k,a,t),x in by.items()]))
    info('reported work',len(perf),len(covered))
if __name__=='__main__':stats()
