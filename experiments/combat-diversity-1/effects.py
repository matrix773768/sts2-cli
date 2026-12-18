"""Occurrence-level evidence. The clock is (action, native tap index), not turn number."""
from collections import Counter,defaultdict
FOCUS=('exhaust','block')
POWERS={'DarkEmbrace':'DarkEmbraceCard','FeelNoPain':'FeelNoPainCard',
        'Barricade':'BarricadeCard','Juggernaut':'JuggernautCard'}
def track(trace,rules):
    deck=[c['kind'] for c in trace['root']['entry']['deck']]
    source={k:set(rules[k][0]) for k in FOCUS}
    plays={};pushed={};ex={};fired={};miss=Counter();cs=[];signals=[]
    carried=set(deck)
    buff={};inherited=set();initial=Counter()
    other=0;credit=[];last_gain=None;prompt=None;pending={};last_block=None
    def linked(v):
        name,u,i=v;idx=int(i)
        return 0<=idx<len(deck) and deck[idx]==name and plays.get(u)==(name,i)
    def power(k):
        return buff.get(k,False) and k not in inherited
    def can(k,name):
        return name in carried and bool(source[k]&carried)
    def record(k,cat,actor,giver,at,amount,detail,unresolved=False):
        # A named link is mandatory for the strict tier. False positives from other sources stay broad.
        strict=bool(actor and giver)
        state='strict' if strict else 'unknown' if can(k,cat) and unresolved else 'other'
        signals.append(dict(tag=k,use=cat,state=state,source=giver or '',at=list(at),amount=amount,detail=detail))
    def block_support(current):
        if not current or not credit:return '',False
        if current<=other:return '',True
        return '|'.join(sorted(set(credit))),False
    for t,row in enumerate([dict(events=trace.get('first',[]),cs=[])]+trace['rows'],-1):
        if t==0:
            inherited={k for k,n in trace['root']['opening']['powers'] if k in POWERS and n>initial[k]}
        data=row['events'];attacks=[];keep=None
        for j,line in enumerate(data):
            v=line.split();kind=v[0];at=(t,j)
            if kind=='C':
                cs.append(at)
            elif kind in ('manual','auto'):
                name,u,i=v[1:];plays[u]=(name,i)
            elif kind=='prompt':prompt=v[1:]
            elif kind=='picked':
                if prompt:pending[v[1]]=prompt
                prompt=None
            elif kind=='power' and v[1] in POWERS and v[6].startswith('Player'):
                k=v[1]
                if int(v[2])>0:
                    ok=v[3]==POWERS[k] and linked(v[3:6])
                    buff[k]=buff.get(k,True) and ok
                    if t==-1:initial[k]+=int(v[2])
            elif kind=='push':
                u=v[1];orig=pending.pop(u,None)
                fact=v[2:5]
                if fact[0]=='-' and orig:fact=orig
                conflict=orig is not None and orig!=fact
                pushed[u]=(fact,at,conflict)
            elif kind=='enter':
                u=v[1];event=pushed.pop(u,None);ex.pop(u,None)
                if v[2]=='true' and event and event[1][0]==t and v[3]=='false':
                    fact,when,amb=event
                    valid=fact[0] in source['exhaust'] and linked(fact) and not amb
                    ex[u]=(fact[0] if valid else '',amb or fact[0]=='-',when)
                fired[u]=(at,v[2]=='true')
            elif kind in ('feel','dark'):
                u=v[1];n=int(v[2]);k='FeelNoPain' if kind=='feel' else 'DarkEmbrace'
                if n<=0:miss[k+'_no_result']+=1;continue
                if u not in fired or not fired[u][1] or fired[u][0][0]!=t:
                    miss[k+'_no_entry']+=1;continue
                who,amb,when=ex.get(u,('',False,None));active=power(k)
                record('exhaust',POWERS[k],active,who,at,n,dict(uid=int(u),push=when,entered=fired[u][0]),
                       amb or (bool(who) and k not in buff))
            elif kind=='block':
                n,after=map(int,v[1:3]);c=v[3:6]
                if n==after:credit=[];other=0
                who=c[0] if c[0] in source['block'] and linked(c) else ''
                if who:credit.append(who)
                else:other+=n
                last_block=(n,c,at,who);last_gain=n
            elif kind=='gain' and v[2].startswith('Player'):
                n=int(v[1])
                if last_gain!=n:other+=n
                last_gain=None
            elif kind in ('jug','slam','ash'):
                attacks.append([v,at,False])
            elif kind=='damage' and attacks and v[3]=='Monster':
                attacks[-1][2]=True
            elif kind in ('jug_done','attack_done'):
                assert attacks
                m,action,hit=attacks.pop();typ=m[0]
                assert (kind=='jug_done')==(typ=='jug')
                if not hit:
                    miss[typ+'_no_damage_event']+=1
                    continue
                if typ=='jug':
                    c=m[2:5];n=int(m[1])
                    assert n>0
                    same=bool(last_block and last_block[0]==n and last_block[1]==c and last_block[2][0]==t)
                    who=last_block[3] if same else ''
                    record('block','JuggernautCard',power('Juggernaut'),who,at,n,dict(start=action,block=last_block[2] if same else None),
                           bool(c[0] in source['block'] and linked(c) and (not same or 'Juggernaut' not in buff)))
                elif typ=='slam':
                    val=int(m[2])
                    if val<=0:miss['zero_slam']+=1;continue
                    assert int(m[1])==val and m[3]=='BodySlam'
                    who,amb=block_support(val)
                    record('block','BodySlam',linked(m[3:6]),who,at,val,dict(start=action,other_cap=other),
                           amb and linked(m[3:6]))
                else:
                    tokens=m[6].split(',') if len(m)>6 else []
                    if not tokens:miss['zero_ash']+=1;continue
                    assert m[3]=='AshenStrike'
                    used=[u for u in tokens if ex.get(u,[''])[0]]
                    who='|'.join(sorted({ex[u][0] for u in used}))
                    record('exhaust','AshenStrike',linked(m[3:6]),who,at,len(tokens),
                       dict(start=action,targets=used,damage=int(m[1])),
                       linked(m[3:6]) and any(ex.get(u,('',False))[1] for u in tokens))
            elif kind=='keep':keep=(int(v[1]),at)
            elif kind=='retained':
                n=int(v[1])
                if keep and n>0 and keep[0]==n:
                    who,amb=block_support(n)
                    record('block','BarricadeCard',power('Barricade'),who,at,n,dict(start=keep[1],other_cap=other),
                           amb or (bool(who) and 'Barricade' not in buff))
                if n==0:credit=[];other=0
                else:other=min(other,n)
                keep=None
        assert not attacks and keep is None
        assert data.count('C')==len(row['cs'])
    for event in signals:
        pos=tuple(event['at'])
        after=[k for k,stamp in enumerate(cs) if stamp>pos]
        event['post']=after
        event['before']=sum(stamp<pos for stamp in cs)
        event['ends_now']=not after and trace['rows'][max(0,pos[0])]['turn']==trace['rows'][-1]['turn']
    return dict(events=signals,clock=cs,miss=dict(miss))
def summarize(items,tag):
    found=[e for e in items if tag=='union' or e['tag']==tag]
    full=[e for e in found if e['state']=='strict']
    post={j for e in full for j in e['post']};broad={j for e in found for j in e['post']}
    unknown=not post and any(e['post'] and e['state']=='unknown' for e in found)
    return dict(strict=int(bool(full)),hit=int(bool(post)),unknown=int(unknown),Cs=len(post),post=sorted(post),
        no_post=int(bool(full) and not post),prior_end=int(any(e['before'] and e['ends_now'] for e in full)),
        broad=int(bool(broad)),broad_effect=int(bool(found)),broad_C=len(broad),
        ambiguity=int(any(e['state']=='unknown' for e in found)))
