"""Post-lock diagnosis of one of the 24 losing contrasts. No controller updates.
Exhaust the four-card public draw support. The witness policy is restricted to
the initial five cards, never spends the cards Pommel Strike draws and never
conditions on an unrevealed order. Report immediate lethal only."""
from hub7 import *
from swap_f6 import paired
from pairs7 import ticket
import supply7 as supply
from itertools import permutations
import re
P='PommelStrike';A='Anger';DAMAGE='Dismantle';M='MoltenFist';S='SwordBoomerang'
DECK=('DefendIronclad','FranticEscape',M,S)
NAME='w1252Boss'
def sight(x):
    c=x['board'];e,=c['enemies']
    assert c['energy']==3 and c['hp']==10 and e['hp']==71 and e['block']==0
    assert e['attack']==[12,2]and dict(e['powers'])['Vulnerable']==5
    assert dict(e['powers'])['Sandpit']==1 and not c['powers']and not c['potions']
    return tuple(t['kind']for t in c['hand'])
def forecast(x,bits):
    b=x['board'];cards=[]
    for c in b['hand']:
        t=supply.project_card(c)
        if bits&1 and c['kind']==DAMAGE:
            assert t.hit==10 and c['level']==1
            t=t._replace(hits=2)
        if bits&2 and c['kind']==S:
            assert t.hit==3 and c['level']==0
            t=t._replace(hits=3)
        cards.append(t)
    u=supply.Unit(71,5,0,0,0,0,1)
    return max(v[0]for v in supply.build(tuple(sorted(cards)),u,supply.Need(24,3)))
def witness(hand):
    # No play depends on any cards drawn by the last attack.
    return [c for c in (A,M,DAMAGE,S,P)if c in hand and not(c==S and P in hand and M in hand)]
def identify(frame,card):
    b=frame['board'];possible=[]
    for k,s in enumerate(frame['detail']):
        slot=re.search(r'hand_idx: (\d+)',s)
        if slot and b['hand'][int(slot[1])]['kind']==card:possible.append(k)
    assert len(possible)==1,(card,frame['detail'])
    return possible[0]
def tape(x):
    return x['control']['tape']if x['mode']=='T'else x['result']['world']['tape']
def register():
    p=checkpins('FROZEN')
    assert any(r['id']==NAME for r in get(H/'postPairs.json')['rows'])
    files=[W/p['rounds'][0]/m/(NAME+'.gz')for m in ('T','Plan')]
    root=L/'combat-por-2/run01/build/guarded/simulation/crates/sts2-content/src/cards/ironclad'
    stamp('ONETURN',dict(role='Descriptive after results only. Same lost entry. No additional acceptance probe, no tuning.',
        question='Which of two publicly known top pairs buys an immediate win from the next initial hand using only its original attacks?',
        support='Fixed before seeing alternative deals. Up to 500 deterministic public redraw tickets after both observed decisions at step 29. First witness of each of 24 equally probable orders. No empirical frequency inference.',
        effects='First the existing resource projection. Then toggle hits on Dismantle and SwordBoomerang one at a time and jointly. Only first-hand damage, no defense or survival beyond that turn, Pommel Strike last.',
        terminal='Report the actual native outcome of each fixed-order script. A miss is not evidence of no other win. No claim about all possible actions.'),
        extra=files+[root/(k+'.rs')for k in ['sword_boomerang','dismantle']],modules=['capacity7.py'])
def run():
    checkpins('ONETURN')
    setup();guard(True)
    regs={m:get(W/'final'/m/(NAME+'.gz'))for m in ('T','Plan')}
    z=regs['Plan']
    assert regs['T']['b']==z['b']and tape(z)[:24]==tape(regs['T'])[:24]
    l=next(t for t in z['result']['world']['search_log']if t['step']==24)
    paths=l['options'];assert len(paths)==69
    assert not any({A,DAMAGE}<=set(c['kind']for c in q['end'].get('top',[]))for q in paths)
    results=[];cases={};receipts=[]
    with closing(port.Paired())as h:
        for j in range(500):
            key=ticket(125,j,58);sides={}
            for m,obj in regs.items():
                t=tape(obj)[:30]
                f=paired(h,obj['b'],t,29,key)
                entry=f[29]['board']
                assert sorted(c['kind']for c,n in entry['bag']for _ in range(n))==sorted(DECK)
                assert f[29]['detail'][t[29]]=='EndTurn'
                hand=sight(f[30])
                assert hand[:2]==(DAMAGE,A if m=='T'else P)
                rest=hand[2:]
                assert len(set(rest))==len(rest)==3 and set(rest)<set(DECK)
                sides[m]=(rest,t,hand,f)
            order=sides['T'][0];assert order==sides['Plan'][0]
            if order in cases:continue
            cases[order]=j
            for m,(_,t,hand,f)in sides.items():
                actions=witness(hand);prices=[forecast(f[30],i)for i in range(4)]
                states=f[29:];history=[]
                for name in actions:
                    index=identify(f[-1],name)
                    history.append((name,index))
                    t=t+[index]
                    prev=f[-1]
                    f=paired(h,z['b'],t,29,key)
                    assert f[-2]['board']==prev['board']and f[-2]['detail']==prev['detail']
                    states.append(f[-1])
                last=f[-1];won=bool(last.get('settled',0)>0)
                if won:
                    assert prices[-1]>=71
                    dealt=71
                else:
                    assert 'board'in last
                    dealt=71-last['board']['enemies'][0]['hp']
                    assert prices[-1]==dealt<71,(m,j,hand,prices,dealt)
                receipts.append(dict(m=m,key=key,tape=t,steps=history,states=states))
                results.append(dict(mode=m,missing=next(iter(set(DECK)-set(order))),order='.'.join(order),
                    keyIndex=j,play='.'.join(actions),raw=prices[0],two=prices[1],three=prices[2],both=prices[3],
                    lethal=int(won),dealt=dealt,hp=last.get('settled','')))
            if len(cases)==24:break
            pulse('observeSupply')
    assert set(cases)==set(permutations(DECK,3))
    log(W/'supplyAfter.gz',dict(rows=results,receipts=receipts,attempted=j+1))
    print('witnesses',len(cases),j+1,'full',len(results),sum(x['lethal']for x in results),flush=True)
def check():
    checkpins('ONETURN')
    setup();guard(True)
    obj=get(W/'supplyAfter.gz')
    rows=obj['rows']
    b=get(W/'final/Plan'/(NAME+'.gz'))['b']
    with closing(port.Paired())as h:
        for x,y in zip(rows,obj['receipts'],strict=True):
            assert y['key']==ticket(125,x['keyIndex'],58)
            fresh=paired(h,b,y['tape'],29,y['key'])
            assert fresh[29:]==y['states']
            assert x['lethal']==int(fresh[-1].get('settled',0)>0)
            assert tuple(x['order'].split('.'))==sight(fresh[30])[2:]
    for mode in ['T','Plan']:
        for missing in DECK:
            items=[r for r in rows if r['mode']==mode and r['missing']==missing]
            assert len(items)==6
            pts=set(tuple(r[k]for k in ('raw','two','three','both','dealt','lethal'))for r in items)
            assert len(pts)==1
            print(mode,missing,pts)
    table('CAPACITY',rows)
if __name__=='__main__':dict(lock=register,run=run,check=check)[sys.argv[1]]()
