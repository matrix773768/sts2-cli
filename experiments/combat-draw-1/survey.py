"""Probe real a4 openings and second-turn roots. Counts include work later rolled back."""
from panel import *
import trace9
def metrics(r,z):
    s=z['s'];v,l,types=s['scan'];w=s['work']
    assert len(v)==w['menus']
    hu=Counter();by_context=defaultdict(set);by_hp=defaultdict(set);by_hand=defaultdict(set)
    bags=defaultdict(set);cnt=Counter();turn=v[0][1]
    for d,t,m,lane,hand,bag,ct,rest,hp,top,bottom,discard,choice,e,par,draw,clock in v:
        cnt.update(dict(edges=clock[0]+clock[2],dup=clock[2],edge_ns=clock[1]+clock[3],dup_ns=clock[3]))
        if d==0:continue
        k=tuple(hand);b=tuple(map(tuple,bag))
        by_context[ct].add(k);by_hp[rest].add(tuple(hp));by_hand[k].add(lane);bags[b].add(lane)
        hu[k]+=1
        cnt['multi']+=t>=turn+2
        cnt['hp_req']+=len(by_hp[rest])>1
        cnt['shared_context']+=len(by_context[ct])>1
        cnt['switch_lane']+=len(by_hand[k])>1
        cnt['switch_bag']+=len(bags[b])>1
        cnt['late']+=t>turn
    q=Counter()
    for lane,i,j,db,da,gb,ga,due,choices,prob,step,end,top,bottom,h0,h1 in l:
        reason='terminal'if end else 'pinned' if top+bottom else 'pile_grew'if da>db else 'no_draw_drop' if db==da else 'turn_drop' if step else 'mid_drop'
        q[reason]+=1
        q['small']+=db<10
    a=v[0];b=z['entry']['first']['board']
    reason='pending' if a[12]else 'known'if a[9]+a[10]else 'short' if a[15]<10 else 'screen_pass'
    return dict(key=r['key'],cell=r['cell'],stage=r['stage'],donor=r['donor'],turn=turn,hand=len(a[4]),bag=a[15],
        types=len(a[5]),discard=a[11],first_bar=reason,network=w['net'],fuel=w['fuel'],menus=len(v),different_hands=len(hu),
        repeat=sum(n-1 for n in hu.values()),distinct_bags=len(bags),distinct_contexts=len(by_context),distinct_hp_contexts=len(by_hp),
        **{k:cnt[k]for k in 'edges dup edge_ns dup_ns switch_lane switch_bag late multi shared_context hp_req'.split()},
        probes=len(l),**{k:q[k]for k in 'terminal pinned pile_grew no_draw_drop turn_drop mid_drop small'.split()},
        cross=s['mass'][0][7],rep=s['mass'][0][10],net_ns=w['net_ns'],rule_ns=w['rule_ns'],menu_ns=w['menu_ns'])
def survey():
    verify();rows=[];c=Counter()
    with closing(Host('survey')) as host:
        for r,q in roots('pilot'):
            stamp='probe/'+r['key']+'.gz'
            y=get(stamp)if (OUT/stamp).exists()else host.ask(**q,once=True,trace=True)
            assert 'gap'not in y,(r['key'],y.get('gap'))
            expected=get("base/"+r['id']+".gz")['fight']['rows'][r['at']]
            assert y['a']==expected['a']and y['entry']['key']==expected['k']
            s=y['s'];assert all(s[k]==x for k,x in expected['s'].items() if k not in ('work','trace'))
            c.update(trace9.treeproof(s))
            row=metrics(r,y)
            if not (OUT/stamp).exists():save(stamp,orjson.dumps(y))
            rows.append(row)
    export('SURVEY.csv',rows)
    out=[]
    for a in ('all','open','mid',*CELLS):
        z=[p for p in rows if a in ('all',p['stage'],p['cell'])]
        p={k:sum(q[k]for q in z)for k in 'menus late multi hp_req shared_context switch_lane switch_bag edges dup edge_ns dup_ns network net_ns rule_ns menu_ns probes terminal pinned pile_grew no_draw_drop turn_drop mid_drop small'.split()}
        p.update({k:sum(v['first_bar']==k for v in z)for k in ('pending','known','short','screen_pass')})
        out.append(dict(scope=a,n=len(z),mean_cross=mean(v['cross']for v in z),mean_rep=mean(v['rep']for v in z),**p))
    info('survey',out[0],c);export('SURVEY_TOTAL.csv',out)
if __name__=='__main__':survey()
