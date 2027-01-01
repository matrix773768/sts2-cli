"""Public local solver for the isolated one-enemy deadline. Bounded candidate
family: two returns and strongest immediate third attack. Never inspect a real next hand."""
from teacher8 import *
from itertools import permutations,combinations
import re
from capacity7 import forecast,witness,identify
K='w1252Boss';DAMAGE='Dismantle';P='PommelStrike';A='Anger';S='SwordBoomerang';M='MoltenFist'
T='TwinStrike';J='Stomp'
def key(c):return (c['kind'],c['level'])
def leg(x):
    for i,w in enumerate(x['detail']):
        m=re.search(r'hand_idx: (\d+)',w)
        if m:yield i,x['board']['hand'][int(m[1])]
def name(x):
    return [(c['kind'],c['level'])for c in x]
def hit(c):
    return max(0,c['damage']*3//2)*{DAMAGE:2,S:3,T:2}.get(c['kind'],1) if c['card_type']=='Attack' else 0
def solve(cards):
    # One vulnerable target, no incoming reaction. Do not spend drawn cards.
    ranked=sorted((c for c in cards if hit(c)),key=lambda c:(c['kind']==P,c['kind'],c['level']))
    best=(0,0,[])
    for n in range(1,len(ranked)+1):
        for group in combinations(ranked,n):
            group=sorted(group,key=lambda c:c['kind']==J)
            if sum(max(0,3-i)if c['kind']==J else c['base_cost'] for i,c in enumerate(group))>3:continue
            v=sum(hit(c)for c in group)
            best=max(best,(v,-n,name(group)))
    return best
def distribution(cards,unknown,hp):
    rows=[]
    for rest in permutations(unknown,3):
        v,n,m=solve(cards+list(rest))
        rows.append(dict(rest=name(rest),damage=v,path=m,win=int(v>=hp)))
    return rows
def generate(obs,b,head):
    out=[]
    def see(seq):return obs(**h.pv.hdr(b),actions=head+seq,init=True)[-1]
    x=see([])
    assert x['board']['energy']==3 and x['board']['hp']==30
    eligible=[(i,c)for i,c in leg(x)if c['kind']!='Headbutt' and c['card_type']=='Attack']
    # Allocate the non-return slot by current realizable output.
    i,c=max(eligible,key=lambda v:hit(v[1]));first=[i]
    def options(prefix):
        at=see(prefix);idx=next(i for i,c in leg(at)if c['kind']=='Headbutt')
        t=prefix+[idx];frame=see(t);ch=frame['board']['choice']
        assert ch['kind']=='PutBack'
        used=set()
        for j,(k,u,card,*_)in enumerate(ch['options']):
            code=key(card)
            if code in used:continue
            used.add(code)
            assert str(j)+')' in frame['detail'][j]
            yield t+[j]
    for firstpick in options(first):
        for seq in options(firstpick):
            frame=see(seq);board=frame['board'];e=board['enemies'][0]
            assert e['hp']==71 and board['hp']+board['block']-24==10 and e['attack']==[12,2]
            unknown=[c for c,m in board['bag']for _ in range(m)]
            assert len(unknown)==4 and len(board['top'])==2
            table0=distribution(board['top'],unknown,e['hp'])
            out.append(dict(code=name(board['top']),seq=seq+[frame['detail'].index('EndTurn')],
                hits=sum(v['win']for v in table0),avg=sum(v['damage']for v in table0),options=table0))
    return sorted(out,key=lambda x:(-x['hits'],-x['avg'],x['seq']))
def search():
    guard();h.setup()
    z=get(W/'checkHead/Plan'/(K+'.gz'))['doc'];b=z['b']
    w=z['result']['world'];head=w['tape'][:24]
    with closing(h.port.Paired())as obs:options=generate(obs,b,head)
    l=next(x for x in w['search_log']if x['step']==24)
    assert len(l['options'])==69
    menu={tuple(q['actions']) for q in l['options']}
    top={tuple(name(q['end']['top'])) for q in l['options'] if q['end'].get('top')}
    for v in options:
        v.update(old=tuple(v['seq'])in menu,oldTop=tuple(v['code'])in top,offer=v['seq']in l['f6']['offer']['words'])
    log(W/'generated.gz',options)
    groups=Counter(t['hits']for t in options)
    table('RETURNS',[dict(n=i,top=' '.join(k+str(u)for k,u in t['code']),hits=t['hits'],mean=t['avg']/24,old=t['old'],oldTop=t['oldTop'],offer=t['offer'],seq=' '.join(map(str,t['seq'])))for i,t in enumerate(options)])
    print(groups,[(q['code'],q['hits'],q['avg'],q['oldTop'])for q in options[:9]])
def draw(obs,b,t,key0):return paired(obs,b,t,29,key0)[-1]
def execute(obs,b,t,key0,mode):
    f=draw(obs,b,t,key0);u=f['board'];hand=u['hand']
    assert u['energy']==3 and u['hp']==10 and u['enemies'][0]['hp']==71
    init=name(hand);powers=dict(u['enemies'][0]['powers'])
    assert powers['Sandpit']==1 and powers['Vulnerable']==5
    path=[];frames=[f]
    def step(k,level=None):
        nonlocal t,f
        i,c=next((i,c)for i,c in leg(f)if c['kind']==k and (level is None or c['level']==level))
        path.append(key(c));t=t+[i];f=draw(obs,b,t,key0);frames.append(f)
    if mode=='adaptive':
        step(DAMAGE);step(P)
        extra=f['board']['hand'][-1]
        assert sum(n for c,n in f['board']['bag'])==31
        if extra['kind']==DAMAGE:step(DAMAGE)
        elif extra['kind']==A:step(A);step(M)
        elif extra['kind']==P:
            step(P)
            while 'settled' not in f and any(c['kind']==A for i,c in leg(f)):step(A)
        else:step(M)
    elif mode=='new':
        damage,_,seq=solve(hand)
        for k,level in seq:
            if 'settled'in f:break
            step(k,level)
        assert (damage>=71)==bool(f.get('settled'))
    else:
        for k in witness([c['kind']for c in hand]):step(k)
    kill=int(bool(f.get('settled')))
    if not kill:
        t=t+[f['detail'].index('EndTurn')];f=draw(obs,b,t,key0);frames.append(f)
    assert 'settled'in f and f['settled']==kill*16,(init,f.keys())
    return dict(key=key0,mode=mode,tape=t,init=init,frames=frames,path=path,kill=kill,hp=f['settled'],paid=0 if kill else 10)
def verify_cases():
    guard();h.setup()
    data={m:get(Y/'final'/m/(K+'.gz'))for m in ['Plan','T']}
    b=data['Plan']['b'];top=get(W/'generated.gz')[0]
    tape={'Plan':data['Plan']['result']['world']['tape'][:30],'T':data['T']['control']['tape'][:30]}
    tape['new']=tape['Plan'][:24]+top['seq']
    assert tape['T'][:24]==tape['Plan'][:24]
    seen=set();allrows=[];probes=[]
    with closing(h.port.Paired())as obs:
        for i in range(800):
            ticket=770250000000+i*7919
            f=draw(obs,b,tape['T'],ticket);sig=tuple(k for k,u in name(f['board']['hand'])[2:])
            if sig in seen:continue
            seen.add(sig)
            for m in ('T','Plan','new','adaptive'):
                t=tape['Plan'if m=='adaptive'else m]
                r=execute(obs,b,t,ticket,m)
                assert tuple(k for k,u in r['init'][2:])==sig
                if m=='new':assert r['init'][:2]==list(map(tuple,top['code']))
                probes.append(r)
                allrows.append(dict(k=len(seen),mode=m,rest=' '.join(sig),kill=r['kill'],survive=int(r['hp']>0),hp=r['hp'],paid=r['paid'],
                    sequence=' '.join(k+str(u)for k,u in r['path']),f7=forecast(r['frames'][0],0),both=forecast(r['frames'][0],3)))
            if len(seen)==24:break
        assert len(seen)==24
    log(W/'physical-head.gz',probes);table('HEAD',allrows)
    print(i,Counter(x['mode']for x in allrows if x['kill']))
if __name__=='__main__':
    search() if sys.argv[1]=='generate'else verify_cases()
