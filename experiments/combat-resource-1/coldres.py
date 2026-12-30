"""Independent decision and replay reader. No calls to the proposal algorithm."""
from resourceenv import *
from collections import defaultdict
import math
import itertools
from statistics import mean,stdev
MASK=(1<<64)-1
PURCHASE=0xa98476c4fc7733d9
FUTURE=0x51c0d4e90a84c821
def scramble(x):
    x=((x^(x>>30))*0xbf58476d1ce4e5b9)&MASK
    x=((x^(x>>27))*0x94d049bb133111eb)&MASK
    return x^(x>>31)
def keys(step):
    s=scramble(77801387^step)
    nums=[scramble(((s^dom)+0x9e3779b97f4a7c15*i)&MASK)for dom,n in [(0,92),(PURCHASE,16),(FUTURE,16),
        (0x1df304fc240157e9,16),(0x8b5d007a421fcec3,16)]for i in range(1,n+1)]
    assert len(set(nums))==len(nums)
    return nums
def utility(h):return h+46 if h>0 else 0
def difference(right,left):
    assert len(right)==len(left)>1
    costs=[utility(x)-utility(y)for x,y in zip(right,left)]
    return mean(costs),stdev(costs)/math.sqrt(len(costs))
def close(x,y):
    assert len(x)==len(y)and all(abs(a-b)<1.e-6 for a,b in zip(x,y)),(x,y)
def tree(x,step,extra=0):
    if 'grid'not in x:return
    assert x['salt']==scramble(77801387^step)
    if x['clipped']:
        assert x['best']==0 and 'resource'not in x;return
    options=x['options']
    assert x['n']==10 and len(x['grid'])==len(options)==len(x['stats'])
    fee=lambda j,se:.6+.2*se+.8*(options[j][2]<0 or x['agreed']is None)
    top=0;value=0.
    for j,row in enumerate(x['grid']):
        assert len(row)==10
        d,se=difference(row,x['grid'][0])
        cut=.6*fee(j,se)if j else 0
        score=d+options[j][1]*.45-cut
        close(x['stats'][j],[d,se,cut,score])
        if d>0 and score>value:top=j;value=score
    assert top==x['challenger']
    if top:
        a,b=x['test']
        assert len(a)==len(b)==34+extra
        d,se=difference(b,a)
        penalty=fee(top,se)
        score=d+.45*min(options[top][1],0)-penalty
        close(x['teststat'],[d,se,penalty,score])
        if score<=0:top=0
    else:assert x['test']==[[],[]]and x['teststat']is None
    assert top==x['best']
def confirmation(w,late):
    assert w['domain']==(FUTURE if late else PURCHASE)and w['n']==8
    table=w['rows']
    if len(table)<8:
        assert not w['ok']and not w['checks']
        return False
    assert len(table)==8 and all(len(r)==(2 if late else 3)for r in table)
    accepted=True
    for i,j in enumerate([0]if late else[0,2]):
        x=[row[1][0]for row in table];y=[row[j][0]for row in table]
        d,se=difference(x,y)
        floor=.6+.2*se
        close(w['checks'][i],[d,se,floor,sum(v>0 for v in x)-sum(v>0 for v in y)])
        accepted &= d>floor
    assert accepted==w['ok']
    return accepted
def proposal(x):
    n=x['resource'];d=n.get('discovery')
    if not d:
        assert n['state']=='empty';return None
    p=d['package'];a=x['best'];b=p['b']
    assert a==p['a']and a!=b and [x['options'][i][0]for i in (a,b)]==[p['aa'],p['bb']]
    assert p['aa']!=p['bb']and 1<=len(p['uses'])<=2
    assert len(d['choices'])<=4 and len(set(t['j']for t in d['choices']))==len(d['choices'])
    valid=[]
    for k,t in enumerate(d['choices']):
        j=t['j'];assert a!=j
        z=t['cols'];valid.append(None)
        if not t['complete']:continue
        assert len(z)==4 and len(set(y[0]for y in z))==4
        col=[0,0,0,0]
        for g,l,h,ta,tb in z:
            assert l==len(t['uses']) and h[:2]==[x['grid'][i][g]for i in (a,j)]
            assert ta<=l and tb<=l
            col=[v+utility(w)for v,w in zip(col,h)]
        rough=sum(map(utility,x['grid'][j]))-sum(map(utility,x['grid'][a]))
        sc=4*int(rough/2)+4*(col[3]-col[1])+2*(col[3]-col[0])
        assert sc==t['score']
        valid[-1]=sc
        for mark,u in zip(t['marks'],t['uses'],strict=True):
            b0=mark[1]
            assert 1<=b0['turn']-n['turn']<=2
            assert b0['turn']==u['min']==u['until']and b0['action']!=b0['lead']
            assert b0['index']>=len(x['options'][j][0])
    best=max(v for v in valid if v is not None)
    assert best==d['score']and valid.index(best)==d['pick']
    assert d['choices'][d['pick']]['uses']==p['uses']and d['choices'][d['pick']]['j']==b
    assert confirmation(n['confirm'],False)==(n['state']=='buy')
    return p
def parse(v,i):
    act=v['detail'][i];b=v['board']
    parts=re.fullmatch(r'PlayCard \{ hand_idx: (\d+), target: (None|Some\((\d+)\)) \}',act)
    if not parts:return None
    return b['hand'][int(parts[1])],int(parts[3])if parts[3]else None
def caption(v,i):
    x=parse(v,i)
    if x:
        c,t=x
        return f"{c['kind']}+{c['level']}@{c['cost']}"+(f"->{t}"if t is not None else'')
    m=v['detail'][i]
    if m.startswith('DrinkPotion'):
        b=v['board']
        slot=int(re.search(r'potion_slot: (\d+)',m)[1])
        # RunAction indexes the dense current inventory, not the UI belt.
        assert 0<=slot<len(b['potions'])
        return b['potions'][slot]+'#'+str(slot)
    return m
def live(b,u):
    j=u['target']
    if j is None:return True
    if j>=len(b['enemies']):return False
    e=b['enemies'][j]
    return e['hp']>0 and (e['kind'],e['max_hp'])==(u['enemy'],u['max'])
def lookup(v,uses):
    b=v['board']
    if b['choice']is not None or len(b['hand'])>10:return
    gap=sum(max(0,e['attack'][0])*e['attack'][1]for e in b['enemies']if e['attack']and e['hp']>0)-b['block']
    for j,u in enumerate(uses):
        if not live(b,u)or not u['min']<=b['turn']<=u['until']or u['debt']>gap:continue
        if u['target']is not None:
            e=b['enemies'][u['target']]
            if u['cut']>0 and u['cut']<e['hp']+e['block']:continue
        for i in range(len(v['detail'])):
            if parse(v,i)==(u['card'],u['target']) and 0<=u['card']['cost']<=b['energy']:return j,i
def reveal(x,y):
    # Visible event boundaries, not the hidden RNG call count.
    a,b=x['board'],y['board']
    mass=lambda q:sum(v[1]for v in q['bag'])
    return int(a['turn']!=b['turn']or len(b['hand'])>len(a['hand'])or mass(b)<mass(a)or
               a['choice']is None and b['choice']is not None)
def checkfight(rec,seq,extra,ctr,reg=None,arm=None,whole=False):
    tape=rec['tape'];moves=[caption(f,i)for f,i in zip(seq[:-1],tape,strict=True)]
    assert [f['index']for f in seq[1:]]==tape
    assert rec['settled']==seq[-1]['settled'] and rec['won']==(rec['settled']>0)
    assert rec['drink']==sum(f['detail'][i].startswith('DrinkPotion')for f,i in zip(seq,tape))
    for f,i in zip(seq,tape):
        name=f['detail'][i]
        if name.startswith('DrinkPotion'):
            slot=int(re.search(r'potion_slot: (\d+)',name)[1])
            slots=f['board']['potion_slots']
            if slot<len(slots):ctr['shifted']+=int(slots[slot]!=slot)
            else:ctr['belt_missing']+=1
    assert rec['fees']==[sum(max(a-b,0)for a,b in f['paid'])for f in seq[1:]]
    assert rec['paid']==sum(rec['fees'])
    ctr['fights']+=1;ctr['moves']+=len(tape)
    pending=[];history=[];last=-1;attempts=0
    for step,turn,_,_,x in rec.get('log',[]):
        assert step>last;last=step
        tree(x,step,extra)
        ctr['decisions']+=1
        if 'grid'not in x:continue
        ctr['tables']+=1;ctr['clipped']+=x['clipped']
        actual=x['options'][x['best']][0]
        n=x.get('resource',{})
        if pending and not x['clipped']:assert n.get('phase')=='future'
        if n:
            v=seq[step];b=v['board']
            assert n['turn']==b['turn']
            if n['phase'] in ('discover','force'):
                assert not pending
                if n['phase']=='discover':
                    attempts+=1
                    assert attempts==n['index']and attempts<=(2 if whole else 1)
                    assert step<28 and (whole or step==0)
                    p=proposal(x)
                    use=n['state']=='buy';change=use
                    ctr['proposals']+=int(bool(p))
                else:
                    assert step==0 and reg and arm in ['00','10','01','11']
                    p=reg['package']
                    assert n['package']==p
                    use=arm[1]=='1';change=arm[0]=='1'
                if p:
                    assert p['aa']==actual
                    if change:actual=p['bb']
                    if use:
                        pending=p['uses'][:]
                        history.append(dict(start=step,born=turn,state='end',waits=0,
                            early=change,first=caption(v,actual[0]),lead=p['aa'][0]!=p['bb'][0]))
            else:
                assert n['phase']=='future'and pending
                h=history[-1]
                assert h['state']=='end'and n['from']==h['start']
                check=lookup(v,pending)
                if not check:
                    pending=[u for u in pending if u['until']>=b['turn']and live(b,u)]
                    assert n['remaining']==len(pending)and n['state']==('wait'if pending else'cancel')
                    h['waits']+=1
                    if not pending:h.update(state='cancel',at=step,dt=n['turn']-n['born'])
                else:
                    slot,index=check
                    assert n['use']==pending[slot]and (n['slot'],n['legal'])==check
                    same=parse(v,actual[0])==parse(v,index)
                    assert same==(n['state']=='already')
                    if not same:
                        ok=confirmation(n['confirm'],True)
                        assert n['state']==('accept'if ok else'refuse')
                        if ok:actual=[index]
                    assert n['repeated_lead']==any(opt[0][0]==index for opt in x['options'])
                    first=h['start']
                    h.update(state=n['state'],at=step,dt=n['turn']-n['born'],other=sum(first<i<step and len(seq[i]['menu'])>1 for i,*_ in rec['log']),
                        public=sum(reveal(seq[i],seq[i+1])for i in range(first,step)),
                        slot=slot,duplicate=n['repeated_lead'],suggest=caption(v,index),take=moves[step],old=caption(v,x['options'][x['best']][0][0]))
                    assert 1<=h['dt']<=2
                    if same or n['state']=='accept':assert h['take']==h['suggest']
                    pending=[]
            assert n['committed']==actual
        assert actual==tape[step:step+len(actual)]
    if reg and arm in ['00','10','01','11']:
        assert len(history)==int(arm[1]=='1'and bool(reg['package']))
    ctr['issued']+=len(history)
    for h in history:ctr[h['state']]+=1
    return dict(history=history,moves=moves)

def verify_sets(f):
    from fractions import Fraction as F
    source=get('answers.gz');first=source['blind'][0]
    records=read(SOLVE)
    assert first['b']==records['phases'][0]['start'] and first['a']==records['phases'][1]['start']
    assert [F(x)for x in first['hit']]==[F(5,21)]*2
    assert len(source['blind'])==5616 and sum(row['both']for row in source['blind'])==45
    for phase in records['phases']:
        assert sum(z['weight']for z in phase['rows'])==phase['den']
    for row in source['blind']:
        if row['a']!=first['a']or row['b']!=first['b']:continue
        totals=[]
        for flag in (False,True):
            for phase in records['phases']:
                h=F(phase['fee'])
                for obs in phase['rows']:
                    k=row['absent']
                    picked=flag and (k<0 or obs['hand'][k]==0)and obs['alt']is not None
                    h+=F(obs['weight'],phase['den'])*F(obs['alt']if picked else obs['base'])
                totals.append(h)
        assert list(map(str,totals))==row['price']
    gains=[F(9),F(3),F(-3)];mass=[F(1,5),F(3,10),F(1,2)]
    assert sum(mass)==1 and sum(x*y for x,y in zip(gains,mass))==F(6,5)
    assert 15-sum(max(0,x)*y for x,y in zip(gains,mass))==F(123,10)
    group=set()
    for k in range(2500):
        bag=keys(k);assert group.isdisjoint(bag);group.update(bag)
    union=set()
    for r in f['rows']:
        for label,n in [('masked-register',1),('paired',8)]:
            for k in range(n):
                seed=int(sha(orjson.dumps(['RES1-FRESH',label,r['id'],k]))[:15],16)+2**60
                assert seed not in group and seed not in union
                union.add(seed)
    return dict(probabilities=True,internal=len(group),external=len(union),overlap=0)
def readscore(f,ids,physical,counters):
    cfg=f['arms'];fixed=get('registered.json');total={}
    for idx in ids:
        r=f['rows'][idx];name=r['id'];path=f'registered/{name}.gz'
        g=get(path);d=g['head'];z=d.get('resource',{})
        assert digest(OUT/path)==fixed['rows'][idx]['receipt']
        t=proposal(d)if z else None
        if t:
            assert t==g['package']
            replay=z['replay']['rows']
            assert [row[0]for row in replay]==list(range(10))
            single=[sum(utility(row[1][j])for row in replay)for j in [1,2]]
            assert g['single']==('10'if single[0]>=single[1]else'01')
            assert g['actual']==('11'if z['confirm']['ok']else'00')
        public=None
        for k in range(f['columns']):
            ident=f'{name}-{k}';q=get(f'score/{ident}.gz');runs=q['runs']
            assert q['lock']==digest(OUT/'registered.json')and q['actual']==g['actual']and q['single']==g['single']
            assert q['r']==r and q['col']==k and q['ticket']==int(sha(orjson.dumps(['RES1-FRESH','paired',name,k]))[:15],16)+2**60
            assert sorted(q['order'])==sorted(runs)==sorted(['00','10','01','11','X','x24'])
            entry={}
            for arm,z1 in runs.items():
                z1=z1['result'];tape=z1['tape']
                seq=physical(**_query(r),init=True,ticket=q['ticket'],actions=tape)
                assert z1['moves']==[x['detail'][j]for x,j in zip(seq,tape)]
                assert z1['public']==sha(orjson.dumps(seq[0])) and z1['last']==sha(orjson.dumps(seq[-1]))
                if public is None:public=seq[0]
                assert public==seq[0]
                first=z1['log'][0][-1]
                if arm==g['actual']:
                    keep=lambda y:{j:o for j,o in y.items()if j not in ['replay','committed']}
                    assert keep(first.get('resource',{}))==keep(d.get('resource',{}))
                    counters['permutations']+=1
                extra=cfg.get(arm,{}).get('extra',0)
                if not extra:
                    assert {j:o for j,o in first.items()if j!='resource'}=={j:o for j,o in d.items()if j!='resource'}
                elif 'grid'in d:
                    assert first['grid']==d['grid']
                entry[arm]=checkfight(z1,seq,extra,counters,g,arm)
            total[ident]=entry
        info(name,counters['fights'])
    return total
def _query(r):
    from hostactive import req
    return req(r)
def readnative(f,ids,host,counters):
    from resport import base
    from hostactive import hp
    allrows={}
    for i in ids:
        r=f['native'][i];name=r['id'];q=_query(r)
        a,b=[get(f'native/full/{p}/{name}.gz')for p in ('main','inverse')]
        assert a['r']==b['r']==r and a['config']==b['config']==f['arms']
        assert set(a['runs'])==set(b['runs'])==set(a['order'])==set(f['arms'])
        assert a['order']==b['order'][::-1]
        root=base(r,host.probe)
        results={}
        for m,y in a['runs'].items():
            assert y['status']=='complete' and y['ns']==y['result']['whole']>0 and b['runs'][m]>0
            z=y['result']
            assert hp.verify12.cold.physical_replay(host.probe,q,z)==root['frame']
            host.independent(root,z)
            counters['FULL']+=1
            seq=host.probe(**q,init=True,actions=z['tape'])
            assert z['proof']['binding']['status']=='verified'
            results[m]=checkfight(z,seq,f['arms'][m].get('extra',0),counters,whole=m=='whole')
            if m in ('one','whole')and name in {s['id']for s in f['rows']}:
                t=get(f'registered/{name}.gz')['head']
                first=z['log'][0][-1]
                assert {k:v for k,v in first.items()if k!='resource'}=={k:v for k,v in t.items()if k!='resource'}
                keep=lambda y:{j:o for j,o in y.items()if j not in ['replay','committed']}
                assert keep(t.get('resource',{}))==keep(first.get('resource',{}))
                counters['physical_invariant']+=1
        allrows[name]=results
        info(name,counters['FULL'])
    return allrows
def worker(label,kind,lane,total):
    from regresource import locked,Paired,api,closing,setup
    setup();f=locked();ctr=Counter()
    if kind=='score':
        with closing(Paired())as obs:
            rows=readscore(f,range(int(lane),len(f['rows']),int(total)),obs,ctr)
    else:
        with closing(api.pv.Verify())as ref:
            rows=readnative(f,range(int(lane),len(f['native']),int(total)),ref,ctr)
    info(ctr,save(f'read/{label}/{kind}-{lane}.gz',orjson.dumps(dict(rows=rows,counters=ctr))))
if __name__=='__main__':
    from regresource import locked,lanes
    args=sys.argv[1:]
    if args[0]=='worker':worker(*args[1:])
    elif args[0]=='sets':info(save('streams.json',verify_sets(locked())))
    else:lanes(2,'worker',*args)
