"""Disposition of every nomination, delivery and risk event from the independently rebuilt table."""
from cold_lethal import *
def analyze(tag,dest):
    path=D/tag;v=read(path/'verified.json');assert v['table']==fh(path/'scores.gz')
    s=read(path/'start.json');p=D/s['plan'];table=read(path/'scores.gz')
    ps=read(p/'start.json');roots=read(D/ps['roster'])[:len(table)]
    assert sig(roots)==ps['root_hash']
    totals=Counter();rows=[];types=defaultdict(Counter);parts=defaultdict(list);arms=defaultdict(list)
    scores=read(path/'results.json')
    for i,m,e,cs in table:
        data=read(p/'plan'/f'{i}.gz');a=data['receipt'];r=roots[i]
        assert a['pub']==r['pub']and m==r['row']['world_key']and e==r['row']['entry_key']
        pub=a['pub'];b=pub['board'];foe,=[f for f in b['enemies']if f['hp']>0]
        j=a['arms']['Plan']['j'];q=a['book'][j]
        outputs=[v[0]for v in cs]
        orig=[v[1]for v in cs]
        extra=[a['book'][z]for z in a['novel']['Plan']]
        side=a['menus']['Goal'].get('nplan',{})
        scope=side.get('scope','off')
        z=a['menus']['P']['count']
        if z==0:level='0'
        elif z<=4:level='1-4'
        elif z<=16:level='5-16'
        else:level='17+'
        def compare(k):
            return statistics.fmean(v['Plan'][0]-v[k][0]for v in outputs)if all(v['Plan']and v[k]for v in outputs)else None
        hp=compare('P');delta=compare('Eval');flags={
          'full':True,'parent_no_menu':not z,'no_extra_slots':not extra,'new_generated':any(not t['in_P']for t in extra),
          'new_selected':not q['in_P'],'new_vs_width':not q['in_P']and not q['in_W'],
          'change_parent':q['seq']!=a['arms']['P']['seq'],'change_eval':q['seq']!=a['arms']['Eval']['seq'],
          'same_lead_new_suffix':not q['in_P']and q['same_P_lead'],'same_end':not q['in_P']and q['same_P_end'],
          'immediate_proposed':any(t['stop']=='win'for t in extra),'immediate_taken':q['stop']=='win',
          'prefix_unknown':q['stop']=='barrier','parent_unresolved':any('score'not in g for g in a['cells'][0][:ps['param']['k']]),
          'won_mean':hp is not None and hp>0,'lost_mean':hp is not None and hp<0,
          'won_extra':delta is not None and delta>0 and not q['in_P'],'lost_extra':delta is not None and delta<0 and not q['in_P'],
          'no_gain_extra':delta==0 and not q['in_P'],'shuffle_proxy':a['goal']['source']=='shuffle proxy',
          'special_transition':len(b['enemies'])>1,'ref':a['ref']}
        totals.update(k for k,v in flags.items()if v)
        winmenu=any(t['stop']=='win'for t in extra)
        for h,(v,base)in enumerate(cs):
            a1=v['Plan'];b1=v['P'];control=base['Plan']
            if not a1 or not b1:continue
            totals.update(dict(observations=1,late=a1[4]=='late',longer=a1[5]>b1[5],extra_moves=a1[5]-b1[5],
                gift=winmenu and q['stop']!='win',missed_deterministic_death=winmenu and not a1[1],
                delivered=not q['in_P'],new_on_time=not q['in_P']and a1[4]in ('now','next','transition'),
                recovered=bool(control and a1[0]>control[0]),sacrificed=bool(control and a1[0]<control[0])))
            for k,row in v.items():
                if row:arms[k].append([b['hp']-row[0],row[5],row[7],row[8],row[9],*row[10:]])
        for k in ('Eval','Plan','Blind','W','P'):
            bill=a['times'][k]
            parts[level,k].append([sum(bill.values())/1e6,bill['propose']/1e6,bill['evaluate']/1e6])
        types[scope].update(k for k,v in flags.items()if v)
        rows.append([i,m,e,r['row']['act'],r['row']['room'],foe['kind'],foe['intent'],b['round'],b['hp'],foe['hp'],a['goal']['goal'],a['goal']['future'],a['goal']['total'],scope,z,len(extra),q['stop'],j,int(not q['in_P']),int(not q['in_W']),hp,delta,compare('Blind'),compare('W')])
    costs=[]
    for (k,a),vals in sorted(parts.items()):
        m=np.array(vals)
        costs.append([k,a,len(vals),*m.mean(0).tolist(),*np.percentile(m[:,0],[50,95]).tolist()])
    def save(name,fields,rows):
        f=io.StringIO();c=csv.writer(f);c.writerow(fields);c.writerows(rows)
        record(dest/name,f.getvalue().encode('utf-8-sig'))
    save('delivery.csv','i donor entry act room enemy intent turn hp enemy_hp goal future mass scope p_menu slots stop selected missing_P missing_W delta_P delta_Eval delta_Blind delta_W'.split(),rows)
    save('cost-by-menu.csv','p_menu arm count mean_ms propose_ms evaluate_ms median_ms p95_ms'.split(),costs)
    perf=read(p/'verified.json')['cost_ms']
    pct={k:dict(loss=np.percentile(np.array(xs)[:,0],[50,90,95,99,100]),mean=np.mean(xs,axis=0))for k,xs in arms.items()}
    result=dict(totals=totals,scope=types,arms=pct,cost_ms=perf,isocost=perf['Blind'][0]/perf['Plan'][0],paired=scores['pairs']['Plan-P']['mean'])
    record(dest/'delivery.json',result)
    print(totals,result['isocost'])
if __name__=='__main__':analyze(sys.argv[1],Path(sys.argv[2]))
