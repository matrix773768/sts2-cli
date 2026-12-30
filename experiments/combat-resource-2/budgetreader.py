"""Independent decision and replay reader. No calls to the proposal algorithm."""
from budgetenv import *
from collections import defaultdict
import math
import itertools
from statistics import mean,stdev
MASK=(1<<64)-1
PURCHASE=0x526573322d636f6e
def scramble(x):
    x=((x^(x>>30))*0xbf58476d1ce4e5b9)&MASK
    x=((x^(x>>27))*0x94d049bb133111eb)&MASK
    return x^(x>>31)
def keys(step):
    s=scramble(77801387^step)
    nums=[scramble(((s^dom)+0x9e3779b97f4a7c15*i)&MASK)for dom,n in [(0,92),(PURCHASE,16)]for i in range(1,n+1)]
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

def route(v,i):
    c,j=parse(v,i)
    return f"{c['kind']}+{c['level']}@{c['cost']}->"+(f'Some({j})'if j is not None else 'None')
def shape(b):
    return [b['hp'],b['block'],b['energy'],[[c['kind'],c['level']]for c in b['hand']],
        [[e['kind'],e['hp'],e['block']]for e in b['enemies']]]
def value(b):
    live=[e for e in b['enemies']if e['hp']>0]
    gap=sum(max(0,e['attack'][0])*e['attack'][1]for e in live if e['attack'])-b['block']
    return 4*(b['hp']-max(gap,0))-sum(10+e['hp']+e['block']for e in live)
def payments(p,seq):
    first=seq[0]['board']
    for l,(i,s,x,bill)in enumerate(zip(p['path'],seq[:-1],p['words'],p['charge'],strict=True)):
        b=s['board']
        assert b['turn']==first['turn']and b['choice']is None
        c,j=parse(s,i)
        assert route(s,i)==x and c['base_cost']>=0 and b['energy']>=bill==c['cost']>=0
        if j is not None:
            target=b['enemies'][j]
            assert target['hp']>0
    assert p['event']==c and p['target']==(None if j is None else [j,target['kind'],target['max_hp']])
    assert p['left']==b['energy']-bill and p['shape']==shape(b)
    assert p['score']==value(b)-value(first)
def bid(x,ctr,revised=True):
    n=x.get('resource',{})
    if n.get('phase')!='trial':return
    menu=n['pool'];original=n.get('original',[])+[v[0]for v in x['options']]
    assert n['aa']==x['options'][x['best']][0]
    ctr['trial']+=1
    for i,p in enumerate(menu):
        assert p['old']==(p['path']in original)
        assert p['covered']==any(q[:len(p['path'])]==p['path']for q in original)
        assert (p['path']==n['aa'])==(i==n['anchor'])
    gain=[0]*3
    for col in n['probe']:
        if col is None:continue
        for k,o in enumerate(col['probe']):
            gain[k]+=o['value']-col['probe'][0]['value']
            if o['value']>col['probe'][0]['value']:
                assert not o['fits']
    assert gain==n['gain']
    for name,b in n['methods'].items():
        z=b['quote'];j=b['j'];p=menu[j]
        assert p['path']!=n['aa']
        if name!='wide':
            r=menu[n['source']]
            assert r['event']==p['event'] and r['target']==p['target']and p['left']>r['left']
        if revised:
            valid=[v for v in b['short']if len(v[2])==10]
            best=max(valid,key=lambda v:sum(map(utility,v[2])))
            assert len(b['short'])<=3 and best[0]==j and best[2]==z['pilot']
            for i,rank,arr,steps in b['short']:
                t=menu[i]
                if name=='wide':check=t['score']*10
                else:
                    assert t['event']==r['event']and t['target']==r['target']and t['left']>r['left']
                    k=min(1 if name=='match1'else 2,t['left']-r['left'])
                    if name in ('match1','match2','demand'):assert gain[k]>0
                    if name in ('cut','delay'):
                        assert any(t['words']==r['words'][:k]+r['words'][k+1:]for k in range(len(r['words'])-1))
                    check=(0 if name=='demand'else 10*(t['score']-r['score']))+(gain[k]if name in ('match1','match2','demand')else 0)
                assert rank==check
        a,c=z['test']
        if len(a)!=8 or len(z['pilot'])!=10:
            assert not z['ok'];ctr['partial']+=1;continue
        close(z['discover'],difference(z['pilot'],x['grid'][x['best']]))
        d,se=difference(c,a)
        close(z['confirm'],[d,se])
        assert z['ok']==(d>.6+.2*se)
        ctr['prices']+=1
def checkfight(rec,seq,extra,ctr,live=False,revised=True):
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
        if n.get('phase')=='trial':
            bid(x,ctr,revised)
            wins=[t for t in n['methods'].values()if t['quote']['ok']]
            if live and wins:
                w,=wins;item=n['pool'][w['j']]
                actual=item['path']
                payments(item,seq[step:step+len(actual)+1])
                ctr['changes']+=1
            assert n['committed']==actual
        elif n.get('phase')=='forced':
            actual=n['committed'];assert actual==n['bb']
        assert tape[step:step+len(actual)]==actual
    return moves
