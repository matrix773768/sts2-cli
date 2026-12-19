"""Locked all-world denominators. Analysis never modifies the model or the roster."""
from base_or import *
from collections import Counter,defaultdict
from itertools import combinations,product
from route_check import report
import csv,io,math,numpy as np
def csvout(d,name,rows,cols=None):
    p=d/(name+'.csv')
    assert not p.exists()
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.part')
    def formatv(x):
        if isinstance(x,float):return f'{x:.10g}'
        if isinstance(x,(list,dict,tuple)):return orjson.dumps(x).decode()
        return x
    with tmp.open('x',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=cols if cols else list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows({k:formatv(v) for k,v in r.items()} for r in rows)
    tmp.rename(p)
def numbers(xs):
    xs=[x for x in xs if x is not None]
    return None if not xs else sum(xs)/len(xs)
def pct(n,m):return 100*n/m if m else None
def nondominated(ls):
    return [x for x in ls if not any(y!=x and y[0]>=x[0] and y[1]>=x[1] for y in ls)]
def summary(a,act):
    boss=a['boss'].get(str(act))
    rooms=[r for r in a['rooms'] if r[0]==act]
    camps=[r for r in a['camps'] if r['act']==act]
    fights=[r for r in a['fights'] if r['act']==act]
    moves=[r for r in a['moves'] if r['act']==act]
    buys=[r for r in a['shops'] if r[0]==act]
    c=Counter(r[2] for r in rooms)
    assert len(rooms)==len(moves)
    first=moves[0] if moves else {}
    menu=int(bool(moves))
    die=[f for f in fights if not f['win']]
    root='-' if not menu else 'clear' if boss and boss['win'] else die[-1]['room'] if die else 'outside'
    cnt=dict(world=a['seed'],arm=a['arm'],act=act,entered=menu,reached=int(bool(boss)),clear=int(bool(boss and boss['win'])),
             failure=root,elite_max=first.get('peak'),elite_with_2=first.get('at2'),elite_with_3=first.get('at3'),
             frontier=nondominated(first.get('frontier',[])),forks=sum(m['forks'] for m in moves),
             immediate=sum(m['immediate'] for m in moves),
             passed_elite=sum(m['immediate'] and m['room']!='Elite' for m in moves),
             limit_lost=sum(m['loss'] for m in moves),early_lost=sum(m['loss'] for m in moves if m['y']<=8),
             elite_rooms=c['Elite'],elite=sum(r['room']=='Elite' for r in fights),
             elite_won=sum(r['room']=='Elite' and r['win'] for r in fights),
             normal_rooms=c['Monster'],ordinary=sum(r['room'] in ('Normal','Weak') for r in fights),
             unknown=c['Unknown'],events=sum(i==act and y not in (0,16) for i,y in a['events']),
             treasure=c['Treasure'],camp_rooms=c['RestSite'],rest=sum(r['choice']=='Rest' for r in camps),
             smith=sum(i==act for i,_,_ in a['smith']),special=sum(r['choice'] not in ('Rest','Smith') for r in camps),
             healed=sum(r['actual'] for r in camps),overflow=sum(r['overflow'] or 0 for r in camps),
             overflow_na=sum(r['overflow'] is None for r in camps),shops=c['Shop'],transactions=len(buys),
             gold_spent=sum(x[3] for x in buys),drinks=sum(x['drinks'] for x in fights),
             outside_potions=a['uses'].get(str(act),0),fights=len(fights),
             net_loss=sum(x['before'][0]-x['post'][0] for x in fights),
             damage=sum(max(x['before'][0]-x['post'][0],0) for x in fights),
             won_loss=sum(x['before'][0]-x['post'][0] for x in fights if x['win']),
             won=sum(x['win'] for x in fights),route_switch=sum(m['changed'] for m in moves),
             rest_switch=sum(i==act and k=='rest' for i,t,k,*_ in a['changes']),camp_choices=len(camps))
    return cnt
def geometry(rows):
    out=[];by=[]
    for k,i in product(ARMS,[1,2]):
        group=[r for r in rows if r['arm']==k and r['act']==i]
        n=len(group);live=[r for r in group if r['entered']]
        x=dict(arm=k,act=i,complete=n,entered=len(live))
        for col in ('reached','clear'):x[col]=sum(r[col] for r in group)
        x.update(reach_all=pct(x['reached'],n),clear_all=pct(x['clear'],n),kill_if_reached=pct(x['clear'],x['reached']),
                 reach_if_entered=pct(x['reached'],len(live)),clear_if_entered=pct(x['clear'],len(live)))
        for cause in ['Weak','Normal','Elite','Boss','Special','outside']:
            x['lost_'+cause]=sum(r['failure']==cause for r in group)
        assert sum(v for k1,v in x.items() if k1.startswith('lost_'))==len(live)-x['clear']
        for measure in ('elite_max','elite_with_2','elite_with_3'):
            z=[r[measure] for r in live if r[measure] is not None]
            x[measure+'_n']=len(z);x[measure+'_mean']=numbers(z)
        out.append(x)
        fields=list(group[0])[list(group[0]).index('forks'):]
        for tag,g in [('all',group),('entered',live),('boss',[r for r in live if r['reached']])]:
            y=dict(arm=k,act=i,scope=tag,n=len(g))
            for m in fields:y[m]=sum(r[m] for r in g)
            by.append(y)
    return out,by
def camp_profile(data):
    counts=defaultdict(Counter)
    for a in data:
        for u in a['camps']:
            b=u['missing']
            tag='full' if b==0 else 'one' if b==1 else '2-5' if b<=5 else '6+'
            for cat in [u['category']]+(['both'] if u['both'] else []):
                v=counts[a['arm'],u['act'],cat,tag]
                for key,value in [('n',1),('rest',u['choice']=='Rest'),('smith',u['choice']=='Smith'),
                                  ('other',u['choice'] not in ('Rest','Smith')),('discard','DiscardPotion' in u['extra']),
                                  ('planned',u['mode']=='planned'),('matched',u['mode']=='matched'),
                                  ('heal',u['actual']),('overflow',u['overflow'] or 0),('overflow_na',u['overflow'] is None)]:
                    v[key]+=int(value)
                if u['choice']=='Rest':v['heal_'+str(u['actual'])]+=1
    out=[]
    for k,i,cat,tag in product(ARMS,[1,2],['both','basic','discard','other_extra','hook','other_option','no_smith','no_heal'],
                                ['full','one','2-5','6+']):
        v=counts[k,i,cat,tag]
        if v['n']==0 and cat!='both':continue
        out.append(dict(arm=k,act=i,category=cat,missing=tag,**{n:v[n] for n in
            ['n','rest','smith','other','discard','planned','matched','heal','overflow','overflow_na']},
            restores={x[5:]:y for x,y in v.items() if x.startswith('heal_')}))
    return out
def groups(data):
    modes=Counter();rc=defaultdict(list);performance=[]
    for k in ARMS:
        a=[v for v in data if v['arm']==k]
        calls=[r for v in a for r in v['controls']]
        for v in a:
            for label,n in v['modes'].items():modes[(k,*label.split('/'))]+=n
        for c in calls:
            for key,(ratio,pred,n) in c.get('relative',{}).items():rc[k,key].append((ratio,pred,n))
        cpu=sum(x['cpu'] for x in a)
        ns=sum(x['decision'] for x in a)
        for kind in ['route','rest']:
            opts=[r for r in calls if r['kind']==kind]
            real=[r for r in opts if r['reason'] in ('matched','planned')]
            flips=sum(r['base']!=r['choice'] for r in real)
            performance.append(dict(arm=k,kind=kind,worlds=len(a),cpu_s=cpu/1e9,controller_s=ns/1e9,
                mean_ms_call=ns/1e6/len(calls) if calls else None,calls=len(opts),eligible=len(real),switches=flips,
                switch_pct=pct(flips,len(real)),v_calls=sum('relative' in r for r in opts)))
    correction=[dict(arm=k,enemy_phase=e,n=len(v),support=v[0][2],pred=numbers(y for x,y,n in v),
                    mean=numbers(x for x,y,n in v),low=sum(x==.7 for x,y,n in v),high=sum(x==1.4 for x,y,n in v))
                for (k,e),v in sorted(rc.items())]
    return performance,correction,[dict(arm=k,act=i,kind=t,mode=m,n=n) for (k,i,t,m),n in sorted(modes.items())]
def boss_pairs(table,roster):
    stats=[];fields=['hp','cap','ratio','opening','relic','up','deck','smith','cumulative','pot','win','spent','finish','risk']
    for (x,y),i in product(PAIRS,['1','2']):
        both=[];stat=Counter()
        for s in roster:
            if (s,x) not in table or (s,y) not in table:continue
            a,b=[table[s,k]['boss'].get(i) for k in (x,y)]
            stat['complete']+=1
            if a and b:
                if a['enemy']!=b['enemy']:
                    stat['different']+=1
                    stat['different_net']+=a['win']-b['win']
                    continue
                both.append([a,b])
                stat['common']+=1
                stat['rescue']+=int(a['win']>b['win'])
                stat['loss']+=int(a['win']<b['win'])
            elif a or b:
                z='a' if a else 'b'
                stat[z+'_only']+=1
                stat[z+'_only_win']+=(a or b)['win']
        row=dict(pair=x+'-'+y,act=int(i),**{k:stat[k] for k in ['complete','common','rescue','loss','a_only','a_only_win',
                'b_only','b_only_win','different','different_net']})
        row['net']=row['rescue']-row['loss']+row['a_only_win']-row['b_only_win']+row['different_net']
        for j,label in enumerate('ab'):
            for field in fields:row[label+'_'+field]=numbers(b[j][field] for b in both)
        stats.append(row)
    return stats
def binary(d,table,roster):
    csvout(d,'roster',[dict(world=s) for s in roster])
    allstats=[]
    for i,what in product([1,2],['clear','reach']):
        key=what+str(i)
        def label(s,k):
            if (s,k) not in table:return np.nan
            b=table[s,k]['boss'].get(str(i))
            return b['win'] if b and what=='clear' else int(bool(b))
        values={s:[label(s,k) for k in ARMS] for s in roster}
        csvout(d,key,[dict(world=s,**dict(zip(ARMS,[int(v) if np.isfinite(v) else '?' for v in z]))) for s,z in values.items()])
        result=report(roster,values)
        put(d/(key+'.json'),result)
        for pair,x in result['pairs'].items():
            common=result['complete9_pairs'].get(pair,{})
            allstats.append(dict(metric=key,pair=pair,assigned=x['assigned'],complete=x['complete'],a=x.get('pct',[None]*2)[0],
                b=x.get('pct',[None]*2)[1],rescues=x['rescues'],losses=x['losses'],diff=x.get('diff_pp'),
                lo=x.get('bootstrap95_pp',[None]*2)[0],hi=x.get('bootstrap95_pp',[None]*2)[1],
                worst=x['roster_pp'][0],best=x['roster_pp'][1],n9=result['complete9'],diff9=common.get('diff_pp'),
                ci9=common.get('bootstrap95_pp'),constant=x.get('constant')))
    csvout(d,'paired',allstats)
    return allstats
def collect(role):
    files=sorted((U/('audit-'+role)).glob('*.gz'))
    data=[];diffs=[]
    for p in files:
        x=load(p)
        assert x['block']==digest(U/'blocks'/role/(p.stem+'.json'))
        data+=x['results'];diffs+=x['first']
    return data,diffs
def render(role,d):
    data,diffs=collect(role)
    roster=load(U/'lock.json')['seeds'] if role=='confirm' else load(U/'reservation.json')['roles']['pilot']
    ledger=load(U/(role+'.json'))
    receipts={(s,k):h for s,k,h,*_ in ledger['rows']}
    table={(a['seed'],a['arm']):a for a in data}
    assert len(table)==len(data) and set(table)==set(receipts)
    assert len(roster)*9==ledger['assigned']
    stats=binary(d,table,roster)
    rows=[summary(a,i) for a in data for i in (1,2)]
    o,r=geometry(rows)
    for name,v in [('outcomes',o),('resources',r),('camp',camp_profile(data)),('per_world_act',rows)]:
        csvout(d,name,v)
    for name,v in zip(['cost','correction','callbacks'],groups(data)):csvout(d,name,v)
    counts=Counter((x['left'],x['right'],x['kind']) for x in diffs)
    sep=[]
    for k,l in combinations(ARMS,2):
        sep.append(dict(left=k,right=l,n=sum((s,k) in table and (s,l) in table for s in roster),
                        route=counts[k,l,'route'],camp=counts[k,l,'rest']))
    csvout(d,'separation',sep)
    pairs=boss_pairs(table,roster)
    for row in pairs:
        item,=[x for x in stats if x['pair']==row['pair'] and x['metric']=='clear'+str(row['act'])]
        assert row['net']==item['rescues']-item['losses']
    csvout(d,'boss_pairs',pairs)
    entries=[dict(world=a['seed'],arm=a['arm'],act=int(i),receipt=receipts[a['seed'],a['arm']],**b)
             for a in data for i,b in a['boss'].items()]
    csvout(d,'entries',entries)
    csvout(d,'receipts',[dict(world=a['seed'],arm=a['arm'],status=a['status'],sha256=receipts[a['seed'],a['arm']],
            signature=a['signature'],steps=a['steps'],hard=a['hard'],cpu_ns=a['cpu'],decision_ns=a['decision'],
            b=a['checks'].get('b_passed',0),c=a['checks'].get('c_passed',0),fights=len(a['fights'])) for a in data])
    csvout(d,'missing',[dict(world=s,arm=k,reason='deadline' if (U/'stop').exists() else 'undispatched')
                    for s in roster for k in ARMS if (s,k) not in table],['world','arm','reason'])
    print(role,len(data),len(entries),len(diffs),elapsed())
if __name__=='__main__':
    if sys.argv[1]=='confirm':
        assert (U/'confirm.json').exists()
        render('confirm',L)
    else:render('measure',U/('smoke'+str(time.time_ns())))
