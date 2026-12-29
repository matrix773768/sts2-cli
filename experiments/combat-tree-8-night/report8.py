"""Compact disclosures and paired sensitivity checks. Reads closed decisions, never takes a new action."""
from book8 import *
from post8 import check_light,report
def freeze_record():
    f=locked();plan=original();idx=get('allocation.json')
    assert f['plan']==digest(OUT/'plan.json')and idx['pin']==digest(OUT/'freeze.json')
    assert all(digest(HERE/k)==h for k,h in f['files'].items())
    s=get('start.json')
    fields={k:f[k]for k in ['at','remaining','base','branch','plan','config','tag','sha','relay','asset','a51','source','collection','candidate',
        'red','live','eb','cells','natural','natural_config','deeper_uniform','natural_event_count','files','completion','primary','budget','natural_method','review','stop']}
    r=dict(task='COMBAT-TREE-8-NIGHT',start=START,deadline=s['end'],kit=s['kit'],policy=idx['pin'],freeze=fields,
        h2=s['h2'],panel=PIN,registry=REG,original_fight_plan=plan['ordinary'],capacity=idx['available'],assigned=idx['denom'],
        allocation=digest(OUT/'allocation.json'),check=digest(OUT/'panel-check.json'),panel_host=s['panel'],
        sources={k:s['official'][k]['sha256']for k in ('actor','collector','value')},
        confirmation={k:digest(OUT/f'reprices/{k}/plan.json')for k in ('primary','targeted')},
        independent_readback=digest(OUT/'review/conclusion.json'))
    report('BINDINGS.json',r)
def eb():
    results=[]
    for a in 'TKR':
        z=get(f'eb/{a}_interleaved.json')
        assert z['rankable']and z['panel']==PIN and z['quota']==64
        for name,p in z['pairs'].items():
            v=z['cluster_bootstrap_95']['intervals'].get(name,{})
            row=dict(arm=a,group=name)
            row.update({k:round(w,6)if type(w)==float else w for k,w in p.items()if k!='over_20x_slots'})
            for k in ('win_delta_pp','settled_delta_hp'):
                row[k+'_lo'],row[k+'_hi']=[round(x,6)for x in v[k]]if k in v else('','')
            results.append(row)
    report('PANEL_PAIRS.csv',results)
def sensitivities():
    u=list(ledger())
    complete=[r for r in u if all(view(r,k)['full']for k in ('T','P','K','U','R'))]
    assert len(u)==2304 and len(complete)==2303
    data=[]
    for purpose,group in [('full_reference',u),('all_five',complete),
       ('without_phrog_posthoc',[v for v in complete if v['enc']!='PHROG_PARASITE_ELITE']),
       ('phrog_posthoc',[v for v in complete if v['enc']=='PHROG_PARASITE_ELITE'])]:
        for ab in ['KU','RU','KR','TP','KP']:
            matches=[x for r in group if (x:=pair(r,*ab))]
            row=dict(group=purpose,test=ab[0],baseline=ab[1],assigned=len(group),missing=len(group)-len(matches),**combat(matches))
            if purpose=='all_five':info(ab,row['n'],row['rescued'],row['lost'],row['hp'],row['hp_lo'],row['hp_hi'],row['ratio'])
            data.append(row)
    report('ROBUSTNESS.csv',data)
    for k in range(3):
        for x,y in [('win','win'),('hp','hp'),('ms','ms')]:
            left=next(r for r in data if r['group']==['all_five','without_phrog_posthoc','phrog_posthoc'][k]and r['test']=='K'and r['baseline']=='U')
            rel=next(r for r in data if r['group']==left['group']and r['test']=='R'and r['baseline']=='U')
            key=next(r for r in data if r['group']==left['group']and r['test']=='K'and r['baseline']=='R')
            assert abs(left[x]-rel[y]-key[x])<0.00002
    rawrows=[]
    for cell in CELLS:
        for enc in sorted({v['enc']for v in u if v['cell']==cell}):
            subset=[v for v in u if v['cell']==cell and v['enc']==enc]
            for a,b in ('TP','KU','KR'):
                m=[x for r in subset if (x:=pair(r,a,b))]
                if not m:continue
                rawrows.append(dict(cell=cell,enc=enc,test=a,baseline=b,n=len(subset),matched=len(m),
                   donors=len({t[0]for t in m}),test_wins=sum(x['won']for d,x,y in m),baseline_wins=sum(y['won']for d,x,y in m),
                   rescued=sum(x['won']>y['won']for d,x,y in m),lost=sum(x['won']<y['won']for d,x,y in m),
                   hp=round(mean(x['settled']-y['settled'] for d,x,y in m),5),mean_ms=round(mean(x['whole']/1e6 for d,x,y in m),5),
                   slow=round(max(x['whole']/1e6 for d,x,y in m),5)))
    report('ENCOUNTERS.csv',rawrows)
    group=next(v for v in u if v['arms']['T']['stats'].get('multi',0)==0)
    whole=read(OUT/arm_file(entries()[group['i']],'T'))['result']
    print('single',group['ident'],group['enc'],group['entry'],len(whole['tape']),whole['settled'],len(whole.get('math',{}).get('quotes',[])))
    for record in u:
        if not record['arms']['K']['full']:
            print('gap',record['ident'],[(a,b.get('settled'))for a,b in record['arms'].items()])
def panels():
    data=[];e=get('work/summary.json')['groups']
    for block in e:
        d=Counter(block['values']);n=d['n'];m=d['multi']
        a=block['arm'];track=block['route']
        if track=='P':continue
        q=dict(group=block['group'],arm=a,route=track,n=n)
        for k in ['roots','single','multi','commit','tree_multi','redecide','cap_roots','full_width','order_change','tickets',
                  'sim_steps','reopen','replayed','saved','menu_n','edges','states','shared','table_hits','other_route_hits','table_queries',
                  'avoided','net_calls','step_cap','aborted','bound_fuel','bound_size','bound_menus','atoms','law_nodes','branches_raw',
                  'with_search','with_divergent','with_open','nnue_miss','chance_starts','selected','retained','root_states','root_edges',
                  'tips','selected','top_no_term','top_queries','top_samples','top_open','top_cross','top_same']:
            q[k]=d[k]
        data.append(q)
    report('SEARCH_COUNTS.csv',data)
if __name__=='__main__':
    check_light();freeze_record();eb();sensitivities();panels()
