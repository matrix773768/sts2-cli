"""Trusted summaries. Resample all encounters of a donor together."""
from coverage9 import *
import numpy as np
DRAWS=4999
MISSING=''
def avg(v):
    v=list(v)
    return round(float(mean(v)),6)if v else ''
def interval(v):
    if not len(v):return ['','']
    return [round(float(y),6)for y in np.quantile(v,[.025,.975])]
def boot(donors,x,seed):
    if not donors:return []
    ix={v:j for j,v in enumerate(sorted(set(donors)))};n=len(ix)
    arr=np.zeros((n,len(x[0])+1))
    np.add.at(arr,[ix[v] for v in donors],np.array([[*v,1.]for v in x],dtype=float))
    gen=np.random.default_rng(seed)
    parts=[]
    for j in range(0,DRAWS,160):
        sample=gen.integers(0,n,(min(160,DRAWS-j),n))
        parts.append(arr[sample].sum(axis=1))
    return np.vstack(parts)
def contrast(y,a):
    rows=[r for r in y if a in r['arms']]
    pairs=[(r,r['arms']['E'],r['arms'][a]) for r in rows if r['class9']!='X'and r['arms'][a]['status']=='FULL']
    outcomes=[]
    for r,e,u in pairs:
        alive=e['won'] and u['won']
        outcomes.append([int(e['won'])-int(u['won']),e['settled']-u['settled'],int(alive),
                        *((e[k]-u[k])*int(alive)for k in ('paid','self_hp','drink','discard')),
                        e['drink']-u['drink'],e['discard']-u['discard'],int(e['won']),int(u['won'])])
    ids=[r['donor'] for r,e,u in pairs]
    sm=boot(ids,outcomes,904347)
    res=dict(assigned=len(rows),paired=len(pairs),donors=len(set(ids)),wonE=sum(int(e['won'])for r,e,u in pairs),wonOther=sum(int(u['won'])for r,e,u in pairs),
        save=sum(v[0]>0 for v in outcomes),lose=sum(v[0]<0 for v in outcomes),
        net=sum(v[0]for v in outcomes),survivors=sum(v[2]for v in outcomes),
        changed_first=sum(e['first']!=u['first']for r,e,u in pairs),changed_fight=sum(e['tapehash']!=u['tapehash']for r,e,u in pairs))
    for j,k in enumerate(('dWin','dHP','alive','dPaid_both','dSelf_both','dDrink_both','dDiscard_both','dDrink','dDiscard','eRate','otherRate')):
        if j==2:continue
        d=2 if 3<=j<=6 else -1
        subset=[v[j]for v in outcomes if d==-1 or v[d]]
        res[k]=avg(subset)
        sample=sm[sm[:,d]>0]if len(sm)else []
        res[k+'_lo'],res[k+'_hi']=interval(sample[:,j]/sample[:,d]) if len(sample) else ['','']
    for j,k in [(0,'better_hp'),(1,'worse_hp')]:
        res[k]=sum((1 if not j else -1)*v[1]>0 for v in outcomes)
    res['sub20']=sum(e['whole']<=20*u['whole'] for r,e,u in pairs)
    return res
def contrast_group(data):
    yield 'ALL',data
    for k in ('1','2'):yield 'Act'+k,[x for x in data if x['cell'][0]==k]
    yield 'A1base',[r for r in data if r['cell'] in CELLS[:2]]
    yield 'A1eb',[r for r in data if r['cell'] in CELLS[2:4]]
    yield 'cross',[r for r in data if r['cell']not in CELLS[:2]]
    for k in CELLS:yield k,[r for r in data if r['cell']==k]
def groups(data):
    yield from contrast_group(data)
    for c in CELLS:
        for k in sorted({r['enc']for r in data if r['cell']==c}):
            yield c+'/'+k,[r for r in data if r['cell']==c and r['enc']==k]
def role(r,a):return r['arms'].get(a,{}).get('status')=='FULL'
def timed(name,rows,a):
    assigned=[r for r in rows if a in r['arms']]
    rows=[r for r in assigned if role(r,a)]
    xs=[r['arms'][a]for r in rows]
    rr=[(r,r['arms'][a]['whole']/r['arms']['P']['whole'])for r in rows if role(r,'P')]
    peak=max(rr,key=lambda v:v[1])if rr else (None,'')
    n=len(assigned);k=len(rows);won=sum(int(t['won'])for t in xs)
    s=dict(group=name,arm=a,n=n,full=k,win=won,death=k-won,gap=n-k,win_min=round(won/n,6),win_max=round((won+n-k)/n,6),
        donors=len({r['donor']for r in assigned}),settled=avg(x['settled']for x in xs),paid=avg(x['paid']for x in xs),
        self_hp=avg(x['self_hp']for x in xs),drink=avg(x['drink']for x in xs),discard=avg(x['discard']for x in xs))
    for j in ('whole','cpu','proof_time'):
        v=[x[j]/1e6 for x in xs]
        k='wall'if j=='whole'else j
        s[k+'_ms']=avg(v);s[k+'_p50']=round(median(v),4) if v else ''
        s[k+'_p95']=round(float(np.quantile(v,.95)),4) if v else ''
        s[k+'_max']=round(max(v),4) if v else ''
    s.update(pairedP=len(rr),mean_ratio=avg(x[1] for x in rr),slowest_x=round(peak[1],5)if rr else '',slowest_slot=peak[0]['slot']if rr else '',over20=sum(z[1]>20 for z in rr))
    return s
def depth(name,rows,a):
    ks=('D1','D2','D3','D4','D5','D6','D7','cross_turn','terminal','unopened','representative','fixed','ended_before_1','ended_before_2','ended_before_3','n')
    xs=[r['arms'][a] for r in rows if role(r,a)]
    for split in ('first','next','all'):
        for j in (0,1):
            v=[m for x in xs for key,m in x['mass'].items() if (split=='all'or key.startswith(split)) and key.endswith(str(j))]
            if not v:continue
            q=np.array(v).sum(axis=0);n=int(q[15])
            assert n and abs(sum(q[8:12])-n)<1e-6
            z=dict(group=name,arm=a,split=split,rank=j+1,n=n)
            z.update({k:round(float(val/n),9) for k,val in zip(ks[:15],q[:15])})
            for i in range(3):z['surv_D'+str(i+1)]=round(float(q[i]/(n-q[12+i])),9) if n>q[12+i]+1e-9 else ''
            yield z
def work(name,rows):
    rows=[r for r in rows if role(r,'E')]
    t=Counter();w=Counter();ph=Counter();kind=Counter()
    for x in rows:
        u=x['arms']['E'];w.update(u['work']);t.update(x['counts'])
        kind.update(u['kinds'])
        ph.update({k:v for k,v in u.items()if type(v)==int})
    n=len(rows);roots=sum(kind.values())
    info=dict(group=name,n=n,M=sum(r['class9']=='M'for r in rows),H=sum(r['class9']=='H'for r in rows),
        explicit_free=sum(not r['arms']['E']['work']['g']for r in rows),roots=roots,**{k:kind[k] for k in ('recursive','exact','forced','shallow')})
    for k in ('m','g','verified','phases','overlap','rejoined','returns','phase_done','both_done'):info[k]=t[k]
    for k in ('m','g','rejoin','back','calls','net','prob','rolled','full_law','deferred','opens','refine','fuel','menus','free','moves','nodes','ancestors','heads','budget','excess'):info['original_'+k]=w[k]
    info.update(math_share=round(t['m']/t['verified'],7),math_cycles=t['math_cycles'],general_cycles=t['general_cycles'],
        coarse_math_ticks_s=round(t['math_cpu']/1e9,6),coarse_generic_ticks_s=round(t['general_cpu']/1e9,6),
        math_edge_elapsed_s=round(t['math_wall']/1e9,6),generic_edge_elapsed_s=round(t['general_wall']/1e9,6),
        math_cycle_share=round(t['math_cycles']/max(1,t['math_cycles']+t['general_cycles']),7))
    # No timer tick interpolation per microsecond-scale edge. For each entire
    # fight allocate the timed policy CPU by observed wall share and use the
    # additional replay's thread cycles only for the m/g split.
    parts=Counter()
    for x in rows:
        e=x['arms']['E'];v=x['counts']
        rule=e['cpu']*e['work']['rule_ns']/e['whole']
        total=max(1,v['math_cycles']+v['general_cycles'])
        for path in ('math','general'):
            parts[path]+=rule*v[path+'_cycles']/total
    for path in ('math','general'):info[path+'_cpu_est_ms']=round(parts[path]/1e6/n,6)
    for k in ('menu_ns','rule_ns','prob_ns','net_ns','bridge_ns'):
        info[k.replace('_ns','_ms')]=round(w[k]/1e6/n,5)
    for k in ('policy_ns','live_ns','restore_ns','whole','cpu','proof_time'):
        info[k.replace('_ns','')+'_ms']=round(ph[k]/1e6/n,5)
    info['scheduling_other_ms']=round((ph['policy_ns']-sum(w[k]for k in ('menu_ns','rule_ns','prob_ns','net_ns')))/1e6/n,5)
    info['ipc_other_ms']=round((ph['whole']-ph['policy_ns']-ph['live_ns']-ph['restore_ns'])/1e6/n,5)
    return info
def use(name,rows):
    counts=Counter();cases=Counter()
    for x in rows:
        if role(x,'E'):
            calls=x['arms']['E']['borrow'].copy()
            calls['shared/end_turn_phase']=x['counts']['phases']
            counts.update(calls);cases.update(k for k in calls if calls[k])
    for k,n in counts.most_common():
        if n:yield dict(group=name,mechanism=k,activations=n,fights=cases[k])

def light(x):
    d=dict(slot=x['slot'],cell=x['cell'],rank=x['rank'],enc=x['enc'],cluster=x['donor'],hp=x['start'],path=x['class9'])
    for a in 'EPUGDS':
        v=x['arms'].get(a,{})
        if v and v.get('status')!='FULL':d[a+'_hp']=v['status']
        else:d[a+'_hp']=v.get('settled','')
        for k in ('paid','self_hp','drink','discard','whole','cpu'):
            d[a+'_'+k]=v.get(k,'')
    u=x['arms']['E']
    for k in ('m','g','returns','rejoined'):d[k]=x['counts'].get(k,'')
    for k in ('recursive','forced','exact','shallow'):d[k]=u.get('kinds',{}).get(k,0)
    d['rolled']=u.get('work',{}).get('rolled','')
    return d
def status(data):
    for x in data:
        for a,u in x['arms'].items():
            if u['status']!='FULL' or len(u['attempts'])!=1:
                yield dict(slot=x['slot'],arm=a,cell=x['cell'],enc=x['enc'],status=u['status'],attempts=len(u['attempts']),reason=str(u.get('reason',''))[:180],receipt=u['receipt'])
def run(tag):
    assert get(f'review/{tag}/coverage.json')['count_check_passed']
    data=[r for it,r in labels(tag)]
    tables=defaultdict(list)
    for name,rows in groups(data):
        summary=Counter(r['class9']for r in rows);n=len(rows)
        tables['CELLS'].append(dict(group=name,n=n,M=summary['M'],H=summary['H'],X=summary['X'],
             minimum=(99*n+99)//100,covered=round((n-summary['X'])/n,8),math=round(summary['M']/n,8)))
        for a in 'EPUGDS':
            if not any(a in r['arms'] for r in rows):continue
            tables['STRENGTH'].append(timed(name,rows,a))
            if a!='E' and ('/'not in name or a in 'PU'):tables['PAIRS'].append(dict(group=name,versus=a,**contrast(rows,a)))
            if a in 'EDS' and '/'not in name:
                tables['DEPTH'].extend(depth(name,rows,a))
                if a=='E' and (name in CELLS or name in ('ALL','cross')):tables['DEPTH'].extend(depth('small-'+name,[r for r in rows if role(r,'S')],a))
        if '/'not in name:
            tables['COST'].append(work(name,rows))
            if name in CELLS or name=='ALL':tables['BRIDGE'].extend(use(name,rows))
            for a in 'DSE':
                small=[r for r in rows if role(r,'S')]
                tables['SMALL'].append(timed(name,small,a))
    tables['FIGHTS']=[light(r)for r in data];tables['GAPS']=list(status(data))
    tables['NATURAL']=get(f'review/{tag}/natural.json')
    for name,rows in tables.items():
        exclusive(DOC/(name+'.csv'),csvbytes(rows))
        info(name,len(rows))
    extra=defaultdict(Counter)
    for r in data:
        for a,u in r['arms'].items():
            if u['status']=='FULL':extra[a].update(u['unattributed'])
    exclusive(OUT/f'review/{tag}/other_damage.json',dict(extra))
    info('damage',[(k,sum(v.values()),v.most_common(4))for k,v in extra.items()])
if __name__=='__main__':run(sys.argv[1])
