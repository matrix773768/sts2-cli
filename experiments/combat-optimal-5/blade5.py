"""A separate policy for a single guaranteed-use generation event.
Before exposing the card the solver can value holding the blade. Automatic
release at the first legal opportunity; then play the generated card before
considering ordinary moves. This is an intervention, not a full-menu proof.
"""
from razorqa5 import *
import copy
def find(f,kind):
    arr=[]
    for t,a in enumerate(f['detail']):
        if a.startswith('PlayCard') and f['board']['hand'][int(re.findall(r'\d+',a)[0])]['kind']==kind:arr.append(t)
    return arr
def setup(initial):
    f=copy.deepcopy(initial)
    f.pop('menu',None);f.pop('detail',None)
    return f
def remap(root,old,state,drawn,tally):
    stage=copy.deepcopy(root)
    # Static metadata for all possible generated classes. No access to the
    # actual follow-up zones or unobserved internal RNG.
    b=stage['board'];deck=stage['deck'];[idx]=[j for j,c in enumerate(deck)if c['kind']=='InfernalBlade']
    blade=deck[idx];deck[idx]=copy.deepcopy(drawn)
    b.update(hand=deck[:5],bag=[[c,1]for c in deck[5:]])
    new=Game(stage)
    h,u,r,*x=state
    hole=old.tags.index((76,blade['level']))
    assert (h>>(8*hole))&255==1
    h-=1<<(8*hole)
    assert not any(x[k]for k in [23,24,27,38,52,53,54,55,56])
    pay=old.data[hole][2]
    assert x[18]>=pay
    x[18]-=pay;x[20]=1
    x[42:44]=new.x[42:44]
    bits=x[136:138];x[136:138]=[0,0]
    idxs={}
    for j,v in enumerate(old.data):
        if j==hole:continue
        desc=old.alt[j] if bits[j//8]&(1<<(j%8))else v
        if desc not in new.data:
            q=new.alt.index(desc);x[136+q//8]|=1<<(q%8)
        else:q=new.data.index(desc)
        idxs[j]=q
    def trans(zone):return sum(((zone>>(8*a))&255)<<(8*j)for a,j in idxs.items())
    h,u,r=map(trans,(h,u,r))
    a=new.slot(drawn)
    if drawn['cost_modifiers']==[[0,13]]:x[38]=a+1
    else:assert drawn['kind']=='Whirlwind'
    if new.count[27]:x[37]=1+min(3,tally['attacks'])
    if new.count[74]:x[132]=1+tally['damaged']
    if new.count[50]:x[80]=1+int(tally['hurt']>0)
    if new.x[75]:x[75]=2+tally['exhaust']
    return new,(h+(1<<(8*a)),u,r,*x),a
def decide(g,s,m,moves,n,rng):
    if rng:return rng.choice(moves),None
    # Give priority to immediate offers. For an ordinary step replan at
    # depth one, with a legal public tie-breaker when the whole quote fails.
    if len(moves)==1:return moves[0],None
    q=m.solve(g,s,1,3,4600000,325000)
    if q.get('act')in moves:return q['act'],q
    return next((a for a in moves if a),moves[0]),q
def handoff(p,m,inp,rng=None,trial=0,rule=None,agent=None):
    f=p(**inp)[0];root=setup(f)
    g=Game(f);s=g.init;g.maxhp=f['board']['max_hp']
    track=Counter();logs=[];offer=None;loss=0;generate=None;must=[];branch=None
    for j in range(155):
        b=f['board'];hp=b['hp']
        actions=compare(g,s,m,f);blade=find(f,'InfernalBlade')
        entry=dict(before=sha(raw(f)),state=list(map(str,s)))
        if blade and rule is not None:
            track['exhaust']=len(b['exhaust'])
            allowed,notes=rule(root,g,s,dict(track),m)
            entry['gate']=notes
            if not allowed:blade=[]
        if blade:
            assert not offer and len(blade)==1
            tap=blade[0]
            track['exhaust']=len(b['exhaust'])
            branch=dict(state=entry['state'],root=root,track=dict(track))
            nf=p(actions=[tap])[0]
            assert nf['paid']==[] and len(nf['board']['hand'])==len(b['hand'])
            added=Counter(v['kind']for v in nf['board']['hand'])-Counter(v['kind']for v in b['hand'])
            [offer]=list(added.elements());generate=j
            assert offer in all_cards()
            g,s,slot=remap(root,g,s,choose5.static_cards('AttackPotion')[offer],track)
            g.maxhp=b['max_hp']
            project(g,s,nf['board'])
            assert len(nf['board']['exhaust'])==1+track['exhaust']
            entry.update(action='expose',tap=tap,offer=offer,price=0,mass=[1,33])
            must=[88,89,90,93]if s[41]else [1+4*slot]
        else:
            moves=sorted(actions)
            forced=bool(must)
            if must:
                moves=sorted(set(actions)&set(must));assert moves,(must,actions,offer)
                must=[]
            a,q=agent(g,s,m,moves,j,forced) if agent else decide(g,s,m,moves,j,rng)
            tap=actions[a];nf=p(actions=[tap])[0]
            nxt,paid,w,d=audit_edge(g,s,a,m,hp,nf)
            if a==0:track['attacks']=0;track['hurt']=0
            else:
                if f['detail'][tap].startswith('PlayCard'):
                    card=b['hand'][int(re.findall(r'\d+',f['detail'][tap])[0])]
                    track['attacks']+=int(card['card_type']=='Attack')
                track['hurt']+=int(paid>0)
            track['damaged']+=sum(i>j2 for i,j2 in nf['paid'])
            entry.update(action=g.label(a),tap=tap,quote=q,price=paid,mass=[w,d])
            loss+=paid;s=nxt
        logs.append(entry);f=nf
        if 'board'not in f:
            return dict(offer=offer,at_step=generate,paid=loss,events=logs,terminal=sha(raw(f)),dead=int(f['settled']==0),branch=branch)
    raise ValueError('limit')
def trials(ver,tag,reps):
    seq=iter(itertools.islice(masters('development'),500,5100))
    p=Probe('g3');m=Machine(ver)
    rng=random.Random(34871)
    hits=Counter();errors=Counter();steps=0
    for j in range(reps):
        for k,enc in zip(BLADE,[IDS[4],IDS[8]]):
            template=real(k);base=11 if k==29202 else 10
            cards=template['deck'][base:]
            assert template['deck'][base-1]['kind']=='AscendersBane'
            ctrl=dict(enc=enc,remove=[]if k==29202 else [0],add=[[v['kind'],v['level']]for v in cards],relics=['RazorTooth'])
            inp=prefix(k)if j%20==0 else dict(seed=seed(next(seq),0,0),init=True,control=ctrl)
            try:
                out=handoff(p,m,inp,rng,j)
                steps+=len(out['events']);hits[f"{k}-{out['offer']}"]+=1
            except (ValueError,AssertionError,KeyError,IndexError) as exc:
                tb=traceback.extract_tb(exc.__traceback__)[-1]
                inner=exc.__traceback__
                while inner.tb_next and inner.tb_frame.f_code.co_name!='handoff':inner=inner.tb_next
                scope=inner.tb_frame.f_locals
                offer=scope.get('offer')
                name=f'{k}/{offer}/{tb.name}/{tb.lineno}';errors[name]+=1
                out=dict(error=name,detail=str(exc)[:1800],line=tb.line,events=scope.get('logs',[]))
                if sum(errors.values())<=7:print(j,name,tb.line[:70],str(exc)[:100],flush=True)
            store(f'blade/{tag}/{k}-{j:04}.gz',dict(inp=inp,out=out))
        if j%75==0:print(j,len(hits),sum(errors.values()),now(),flush=True)
    p.close();m.close()
    print(reps*2,steps,len(hits),sum(errors.values()),errors.most_common(6),now(),flush=True)
    store(f'blade/{tag}.json',dict(ver=ver,tag=tag,count=2*reps,actions=steps,hits=hits,bad=errors,at=now()))
def policy(ver,tag):
    assert not read(J/f'blade/{tag}.json')['bad']
    for k in BLADE:
        def go():
            p=Probe('g3');m=Machine(ver);a=stamp(m)
            try:z=handoff(p,m,prefix(k));b=stamp(m)
            finally:p.close();m.close()
            return z,dict(wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2])
        a,x=go();b,y=go()
        for row in [a,b]:
            for evt in row['events']:
                if evt.get('quote'):
                    for name in ['ns','solve_ns']:evt['quote'].pop(name,None)
        assert a==b
        store(f'blade/live/{tag}/{k}.gz',dict(ver=ver,run=a,first=x,second=y,at=now()))
        print(k,a['paid'],a['dead'],a['offer'],len(a['events']),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='test':trials(sys.argv[2],sys.argv[3],int(sys.argv[4]))
    if sys.argv[1]=='live':policy(sys.argv[2],sys.argv[3])
