"""Observed triggers on independent traces, no classification from encounter names alone."""
from contrast_f5 import *
import re
def run():
    evidence=[];counts=Counter()
    def bag(b):return sum(q for _,q in b['bag'])+len(b['top'])+len(b['bottom'])
    for a,c in [('review','paired'),('test_b','bench1'),('history_a','cases')]:
        for p in sorted((W/a/'c').glob('*.gz')):
            id=p.stem;v=get(p);xs=v['frames'];z=get(W/c/'c'/p.name);w=z['result']['world']
            extra=group(z)
            log={x['step']:x for x in w['search_log']}
            for j,(frame,end)in enumerate(zip(xs,xs[1:])):
                i=end['index'];s=frame['detail'][i];b=frame['board'];e=end.get('board')
                root=max(t for t in log if t<=j)
                u=log[root];q=u['f5']['commit']
                assert q[j-root]==i
                def note(t):
                    counts[(c,t)]+=1
                    evidence.append(dict(source=c,id=id,j=j,root=root,move=i,action=s,card=card,event=t,
                        rolled='.'.join(map(str,q)),paid=v['native']['fees'][j],hash=sig([frame,end])))
                m=re.match(r'PlayCard \{ hand_idx: (\d+)',s)
                card=b['hand'][int(m[1])]['kind']if m else ''
                if j in log:
                    if u['stats']['reference_stop']=='unknown_draw':note('refDraw')
                    if u['stats']['known_draws']:note('knownDrawInSearch')
                    if u['stats']['frontier_pending']:note('pendingCut')
                    if u['stats']['stops'].get('mechanism_rng'):note('rngStop')
                    if u['stats']['duplicates']:note('exactDuplicate')
                    if u['stats']['uncertain_kept']:note('ambiguousKept')
                    chosen=u.get('chosen',u.get('chance_override'))
                    if chosen!=None and u['options'][chosen]['end'].get('terminal'):note('chosenTerminal')
                    if 'additional'in extra[j]:
                        d=extra[j]['additional']
                        note(('contest'if 'option'in d else 'free')+('Switch'if d['chosen']!=d['actions'][0]else'Hold'))
                    if 'b_receipts'in extra[j]:note('BApply'if extra[j]['b_receipts']['applied']else'BHold')
                    if 'c_receipts'in extra[j]:note('CApply'if extra[j]['c_receipts']['applied']else'CHold')
                    if 'scores'in u and u['scores'].count(max(u['scores']))>1:note('priceTie')
                    if 'local'in u.get('co',{}):
                        x,y,g=u['co']['local']
                        if g:
                            note('HF')
                            if g['H']:note('Hedge')
                            if x!=y:note('Fswitch')
                if card and sum(k['kind']==card for k in b['hand'])>1:note('sameKind')
                if card and any(r.get('event')=='unknown_draw'and r['prefix']==q[:j-root] and r['reveal_action']==i for r in u['prefixes']):
                    assert j-root==len(q)-1
                    note('activeReveal')
                if b['choice']:
                    note('pending')
                    if 'option: None'in s:note('skip')
                if s.startswith('DrinkPotion'):
                    note('potion')
                    if 'target: Some'in s:note('targetPotion')
                if s=='EndTurn':note('end')
                if e is None:
                    note('win'if end['settled']else'death')
                    continue
                if len(e['hand'])==10 and len(b['hand'])<10:note('reachCap')
                if e['top']and not b['top']:note('top')
                if b['top']and not e['top']and e['hand']and b['top'][0]in e['hand']:note('useTop')
                if s=='EndTurn'and bag(e)>bag(b)and len(e['discard'])<len(b['discard']):note('reshuffle')
                if s!='EndTurn'and any(k=='PersonalHive'for x in b['enemies']for k,_ in x['powers']):
                    count=lambda v:sum(n for r,n in v['bag']if r['kind']=='Dazed')
                    if count(e)>count(b):note('insertDazed')
                if len(e['enemies'])>len(b['enemies']):note('moreEnemies')
                if any(x['hp']>0 and y['hp']<=0 and x['kind']==y['kind']for x,y in zip(b['enemies'],e['enemies'])):note('slotKilled')
                if 'SpeedPotion'in dict(b['powers'])and 'SpeedPotion'not in dict(e['powers']):note('expiry')
                if dict(b['powers']).get('DemonForm') and s=='EndTurn'and dict(e['powers']).get('Strength',0)>dict(b['powers']).get('Strength',0):note('growth')
    table('TRIGGERS',evidence)
    table('COVERAGE',[dict(event=t,**{c:counts[(c,t)]for c in ('paired','bench1','cases')})for t in sorted({k[1]for k in counts})])
    print(len(evidence),len(set(k[1]for k in counts)))
if __name__=='__main__':run()
