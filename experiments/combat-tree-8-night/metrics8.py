"""Streaming telemetry. Keep event hit probabilities and the E58 expected numbers of transitions distinct."""
from pairs8 import *
from itertools import chain
M=['idx']+[f'{k}{d}'for k in ('reach','term','fixed','group','pending','alt')for d in range(9)]+['turns','events','forced','policy','attack','heavy','shuffle','phase','future','paid']
HITS=['attack','heavy','kill','phase','shuffle','draw_choice','death','win','same','open','far','turn','potion','attack_n','cross']
COUNT=['root_edges','root_states','tips','barriers','prefix','pruned','tickets','chance_starts','sim_steps','reopen','inner_edges','inner_states','mu_or_menu','forecast_queue','replayed','saved','inner_offers','step_cap']
CLOCK=['menu','sort','setup','scrub','clone','simulate','continuation','reopen','inner_index','table','form']
def add(d,names,ls,main='',end=''):
    for k,val in zip(names,ls,strict=True):d[main+k+end]+=val
def dist(q,j):
    f=dict(zip(M,q['report']['M'][j],strict=True))
    assert f.pop('idx')==j
    m={k:v/10**12 for k,v in f.items()}
    total=0.
    for d in range(9):
        if d:assert abs(1.-total-m['reach'+str(d)])<=1e-8
        for label in ('term','fixed','group','pending'):
            v=m[label+str(d)];assert 0<=v<=1+1e-8
            total+=v
    assert abs(total-1.)<=1e-8
    return m
def e58(x):
    m=x['math'];c=Counter()
    assert len(m['paid'])==len(m['law'])==len(m['moves'])==len(m['tape'])and all(0<a<=b for a,b in m['law'])
    assert not m['off']and m['quotes']
    assert m['tape']==x['tape']and sum(m['paid'])==x['paid']
    c['observe_ns'],c['adapt_ns'],c['legal_ns'],c['strategy_ns'],c['validate_ns']=m['split']
    c['entry_ns']=m['gate_ns']
    c['physical_random']=sum(a<b for a,b in m['law'])
    for i,q in enumerate(m['quotes']):
        assert q['m']>0 and len(q['report']['M'])==q['m']==len(q['report']['F'])
        assert not q['sampled']and q['report']['F'][q['j']][-1]==q['quote']
        c['roots']+=1;c['menu_n']+=q['m']
        c['single']+=int(q['m']==1);c['multi']+=int(q['m']>=2)
        c['chance_search']+=int(q['exact']>0)
        c['divergent']+=int(q['unique']>q['exact']>0)
        c['tree_multi']+=int(q['m']>=2 and q['exact']>0)
        c['redecide']+=int(q['extra_far']>=1)
        c['cap_roots']+=int(q['issue']>0)
        c['bound_fuel']+=int(q['issue']==1);c['bound_size']+=int(q['issue']==2);c['bound_menus']+=int(q['issue']==3)
        c['aborted']+=q['failed']
        c['edges']+=q['edges'];c['states']+=q['nodes'];c['law_nodes']+=q['exact'];c['atoms']+=q['unique']
        c['branches_raw']+=q['raw'];c['net_calls']+=q['calls'];c['shared']+=q['hits'];c['net_ns']+=q['net']
        c['menu_ns']+=q['generate'];c['law_ns']+=q['chance'];c['backup_ns']+=q['back'];c['order_ns']+=q['order']
        c['dfs']+=q['extra_dfsEdges'];c['por']+=q['extra_pEdges'];c['p_menus']+=q['extra_pMenus']
        c['combinations']+=q['extra_subsets'];c['group_ns']+=q['extra_groupNs'];c['extra_hits']+=q['extra_hits']
        c['deep']+=int(q['extra_far']>=2)
        c['max_level']=max(c['max_level'],q['extra_far'])
        c['modes_'+str(q['extra_far'])]+=1
        # In the E58 wire fixed means continuation, group means an unexpanded
        # front, pending means a grouped representative. See TREE-2 print.rs.
        fs=q['report']['F'];pick=q['j']
        order=sorted(range(q['m']),key=lambda k:(fs[k][-1],k))
        other=next((k for k in order if k!=pick),None)
        for j in range(q['m']):
            v=dist(q,j)
            if q['auto']:
                assert abs((v['paid']+v['future'])-fs[j][-1]/1e9)<1e-5,(j,v['paid'],v['future'],fs[j][-1])
            if j!=pick and j!=other:continue
            who='top_'if j==pick else'next_'
            c[who+'queries']+=1
            for label in ('term','fixed','group','pending'):
                c[who+label]+=sum(v[f'{label}{d}']for d in range(9))
            for k in ('attack','heavy','phase','shuffle','events','turns','paid','future','policy','forced'):
                c[who+k]+=v[k]
            for d in range(1,9):
                c[who+f'active{d}']+=v['alt'+str(d)]
                c[who+f'reach{d}']+=v['reach'+str(d)]
    return c
def exact_trace(z):
    assert len(z['rows'])==len(z['tape'])
    assert [row['a']for row in z['rows']]==z['tape']
    assert sum(max(0,a-b)for r in z['rows']for a,b in r['paid'])==z['paid']
    assert sum(r['op'].startswith('DrinkPotion')for r in z['rows'])==z['drinks']
    assert sum(r['op'].startswith('DiscardPotion')for r in z['rows'])==z['discards']
    p=0
    for i,r in enumerate(z['rows']):
        v=r['s']
        if p>0:
            assert v=={'committed':True}
            p-=1
        elif v.get('forced'):
            assert 'winner'not in v
        else:
            seq=v['menus'][v['winner']]
            assert z['tape'][i:i+len(seq)]==seq
            p=len(seq)-1
            assert all(z['rows'][i+j]['t']==r['t']for j in range(p+1))
        assert r['queue']==p
    assert p==0
def native(z,cfg):
    exact_trace(z)
    c=Counter()
    c['restore_ns']=z['restore_ns']
    c['entry_ns']=(z.get('scope')or{}).get('gate_ns',0)
    for r in z['rows']:
        c['strategy_ns']+=r['ns'];c['observe_ns']+=r['live']
        q=r['s']
        if q.get('committed'):c['commit']+=1;continue
        c['roots']+=1
        if q.get('forced'):c['single']+=1;continue
        c['multi']+=1
        n=q['n'];m=len(q['q'])
        assert m==len(q['menus'])==len(q['diverse'])and m>=2 and q['legal']>=2
        assert n==cfg['samples'] and n*m==q['count'][6]
        assert not q['spectrum']and q['winner']!=q['rival']
        assert all(math.isfinite(v)and abs(v)<10000 for row in q['q']for v in row[1:4])
        order=sorted(range(m),key=lambda j:q['q'][j][3])
        assert [q['q'][j][3]for j in (q['winner'],q['rival'])]==[q['q'][j][3]for j in order[:2]]
        init=sorted(range(m),key=lambda j:q['q'][j][2])
        assert init[:2]==q['base']
        c['menu_n']+=m;c['order_change']+=q['winner']!=q['base'][0]
        c['edges']+=sum(q['count'][k]for k in (0,8,10,14))+q['nnue'][2]
        c['states']+=q['count'][1]+q['count'][11]
        c['chance_search']+=q['count'][7]>0
        c['tree_multi']+=q['count'][7]>0
        c['divergent']+=any(a>1 or b>1 for a,b in q['diverse'])
        c['direct_multi']+=any(a>1 for a,b in q['diverse'])
        c['first_var']+=sum(a>1 for a,b in q['diverse'])
        c['later_var']+=sum(b>1 for a,b in q['diverse'])
        c['later_unique']+=sum(b for a,b in q['diverse'])
        c['first_unique']+=sum(a for a,b in q['diverse'])
        assert all(1<=a<=n and 1<=b<=n for a,b in q['diverse'])
        c['redecide']+=q['count'][9]>0
        c['cap_roots']+=q['count'][0]>=cfg['effort']
        c['full_width']+=m==cfg['width']
        c['net_ns']+=q['nnue'][0];c['net_calls']+=q['nnue'][1]
        c['nnue_miss']+=q['nnue'][3];c['shortlist']+=q['shortlist'][0]
        c['priority_ns']+=q['charge'][0];c['diagnose_ns']+=q['charge'][1]
        c['belt_uses']+=q['belt'][0];c['belt_ns']+=q['belt'][1]
        if 'sand'in q:
            c['sand_plays']+=q['sand'][0];c['sand_more']+=q['sand'][1];c['sand_active']+=int(q['sand'][2])
        c['extra_actions']+=q['interrupt'][0];c['extra_turns']+=q['interrupt'][1]
        add(c,COUNT,q['count'])
        add(c,CLOCK,q['clock'],end='_ns')
        add(c,['table_queries','table_hits','other_route_hits','combinations','avoided'],q['bank'])
        picked,h,marks=q['window'];event=cfg.get('event',0)
        assert len(picked)==len(h)==len(set(picked))
        if not event:
            assert not picked and not q['expanded']and not marks
            assert all(row[2]==row[3]for row in q['q'])
        else:
            assert event in (3,4,5,6,7)and len(picked)==n//2 and set(h)=={cfg['extend']}
            assert [z[0]for z in marks]==list(range(n)) and len(q['expanded'])==m
            assert sorted(z[0]for z in q['expanded'])==list(range(m))
            assert all(abs(q['shortlist'][2][j]-v)<1e-7 for j,_,_,v in q['expanded'])
            if event==3:assert picked==sorted(range(n),key=lambda a:-marks[a][1])[:n//2]
            if event==4:assert picked==list(range(n//2))
            c['selected']+=len(picked);c['retained']+=n-len(picked)
            for a,score,x in marks:
                cat='sel_'if a in picked else'omit_'
                c[cat+'priority']+=score
                for j,val in enumerate(x):c[cat+'kind'+str(j)]+=val>0
        assert not cfg.get('anchor',0)and all(abs(row[3]-q['shortlist'][2][j])<1e-8 for j,row in enumerate(q['q']))
        assert [j for j,_ in q['evidence']]==[q['winner'],q['rival']]
        for j,u in q['evidence']:
            who='top_'if j==q['winner']else'next_'
            assert not u['traces']
            c[who+'queries']+=1;c[who+'samples']+=n
            add(c,HITS,u['sum'],who)
            assert u['sum'][6]+u['sum'][7]<=n
            assert all(0<=k<=n for k in u['sum'][:8])
            c[who+'tail']+=u['tail'];c[who+'no_term']+=n-u['sum'][6]-u['sum'][7]
            c[who+'shallow_price']+=q['q'][j][2];c[who+'total_price']+=q['q'][j][3]
            assert sum(u['depth'])==sum(u['times'])==sum(u['first'])==n
            assert u['sum'][14]==sum(u['depth'][2:])
            for kind in ('depth','times','first'):
                for k,y in enumerate(u[kind]):c[who+kind+str(k)]+=y
    assert c['roots']==c['single']+c['multi']
    return c
def features(x,cfg):
    if x['arm']=='P':
        c=Counter(original_searches=len(x['steps']),original_steps=sum(x['steps']),strategy_ns=x['policy_ns'])
        return 'P',c
    if 'math'in x:return 'E58',e58(x)
    return 'native',native(x,cfg)
def test(label,limit=100000):
    base='study/'+label
    lock=get(base+'/study.json')
    c=Counter()
    for cell,j,i,u in lock['targets'][:limit]:
        x=get(f'{base}/{cell}/{j:04}.gz')
        for a,v in x['arms'].items():
            if 'gap'in v:continue
            try:
                if 'math'in v or a=='P'or 'diverse'in next((r['s']for r in v['rows']if 'winner'in r['s']),{}):
                    route,m=features(v,lock['arms'][a]);c[route]+=1
            except Exception:
                print(cell,j,a);raise
    print('tested',c)
if __name__=='__main__':test(sys.argv[1],int(sys.argv[2])if len(sys.argv)>2 else 100000)
