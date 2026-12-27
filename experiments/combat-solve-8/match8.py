"""Paired service experiment. The control plane may hold row IDs. Policy APIs do not."""
from pw8 import Pair
from clocks8 import *
from scope8 import *
from life8 import Life,life_fact
from contextlib import ExitStack
import os,re
NS=time.perf_counter_ns
def open_live(p,request):
    f,=p(**request,history=True)
    pet=f.pop('pet');past=f.pop('history');ledger=f.pop('revivals')
    b=f['board'];rel=set(dict(b['relics']))
    facts,errs=derive(rel,past,pet)
    assert not errs
    if 'LizardTail'in rel:
        facts['tail_armed']=life_fact(ledger)
        assert facts['tail_armed']is not None
    return dict(f,pet=pet,**facts)
def pull_visible(g,s,u,hand,pile,discard):
    # Stampede is resolved before cleanup. The follow-up end-turn draw
    # is conditional on the visible effects of that auto attack.
    raw_out=u.call(g,'observed',s,0,hand,pile,discard)
    if raw_out==['full']:return None
    cost,d,n,*parts=map(int,raw_out);stride=KEYS+4
    assert n*stride==len(parts)and d>0
    assert sum(parts[::stride])<=d
    return cost,d,[(parts[i],tuple(parts[i+1:i+stride]))for i in range(0,len(parts),stride)]
def restore_auto(g,s,a,u,hp,nf,profile):
    from fractions import Fraction
    b=nf['board']
    hand=g.bin(b['hand']);pile=g.bin(b['top'])+sum(n*g.bit(c)for c,n in b['bag']);discard=g.bin(b['discard'])
    fee,_,_,d,outer=u.step(g,s,a)
    if fee or not outer or any(y[79]!=2 for _,y in outer):return None
    paid=sum(max(0,i-j)for i,j in nf['paid'])
    found=Counter();total=Fraction()
    for w,state in outer:
        assert w>0
        total+=Fraction(w,d)
        if state[27] or not (any(state[3:6])or state[60]or state[236]or state[89]):return None
        got=pull_visible(g,state,u,hand,pile,discard)
        if got is None:return None
        c,den,rows=got
        for v,y in rows:
            assert 0<v<=den
            if c!=paid or (y[123]if g.x[121]else hp-paid)!=b['hp']:continue
            try:project8(g,y,b)
            except AssertionError:continue
            found[y]+=Fraction(w*v,d*den)
    assert total==1
    if len(found)!=1:return None
    (y,mass),=found.items()
    assert 0<mass<=1
    profile[0]+=1
    return y,paid,mass.numerator,mass.denominator
def advance(g,s,a,u,hp,nf,profile):
    b=nf.get('board')
    generated=g.gen or g.pp
    stable_turn=not s[27]and a==0 and not s[79]
    if (b and not b['choice']and not generated and not g.multi_growth and g.enemy!=140 and
        (a==0 and s[79]==1 and any(c[3]and s[0]>>(j*8)&255 for j,c in enumerate(g.data)) or s[79]==2 and s[27])):
        auto=restore_auto(g,s,a,u,hp,nf,profile)
        if auto is not None:return auto
    if (not b or b['choice'] or g.multi_growth or ((generated or g.enemy==105)and not stable_turn) or g.enemy==140 or s[290] or s[79]==2 or
        s[79]==1 and a==0 or a in (82,87)and 43 in (s[29],s[161])or
        (1<=a<=4*len(g.data)and g.data[(a-1)//4][0]in (40,99))):
        profile[1]+=1
        return edge8(g,s,a,u,hp,nf)
    view=view7(g,s)if generated else g
    try:
        hand=view.bin(b['hand'])
        pile=view.bin(b['top'])+sum(n*view.bit(c)for c,n in b['bag'])
        discard=view.bin(b['discard'])
    except (ValueError,KeyError,AssertionError):
        profile[1]+=1
        return edge8(g,s,a,u,hp,nf)
    labels=u.call(g,'observed',s,a,hand,pile,discard)
    if labels==['full']:
        profile[1]+=1
        return edge8(g,s,a,u,hp,nf)
    cost,d,n,*parts=map(int,labels);stride=KEYS+4
    assert n*stride==len(parts)and d>0
    paid=sum(max(0,i-j)for i,j in nf['paid'])
    matches=[]
    for off in range(0,len(parts),stride):
        w=parts[off];y=tuple(parts[off+1:off+stride])
        if w<=0 or w>d or cost!=paid:continue
        if (y[123] if g.x[121] else hp-paid)!=b['hp']:continue
        try:project8(g,y,b)
        except AssertionError:continue
        matches.append((y,paid,w,d))
    if len(matches)!=1:
        profile[2]+=1
        return edge8(g,s,a,u,hp,nf)
    profile[0]+=1
    return matches[0]
def quote0(g,s,u,arm,index):
    q,states=u.plan(g,s,2)
    assert q.get('path'),('open',q)
    return q,states
def drive(p,request,u,arm,choose=quote0,keep=True,cap=160,fast=True):
    # No precomputed row, donor, prior controls, elapsed P time or future in the decision API.
    quotes=[];tape=[];turns=[];codes=[];moves=[];bills=[];probs=[];miss=0;planned=[];mass=[]
    menu_ns=adapt_ns=engine_ns=pick_ns=update_ns=0
    profile=[0]*3
    go=stamp()
    try:
        f=open_live(p,request)
        at=NS();engine_ns+=at-go[0]
        g=Game8(f);s=g.init
        adapt_ns+=NS()-at
        for step in range(cap):
            at=NS()
            actions=compare8(g,s,u,f)
            menu_ns+=NS()-at
            if not planned or planned[0]not in actions:
                if planned:miss+=1
                at=NS()
                q,mass=choose(g,s,u,arm,len(quotes))
                pick_ns+=NS()-at;quotes.append(q);planned=q['path'][:]
            a=planned.pop(0);i=actions[a];b=f['board']
            codes.append(a);tape.append(i);turns.append(b['turn']);moves.append(f['detail'][i])
            at=NS();nf,=p(actions=[i])
            if 'board'not in nf:
                stop=stamp()
                engine_ns+=stop[0]-at
            else:engine_ns+=NS()-at
            at=NS()
            y,bill,w,d=advance(g,s,a,u,b['hp'],nf,profile)if fast else edge8(g,s,a,u,b['hp'],nf)
            bills.append(bill);probs.append((w,d))
            if y is None:
                assert 'board'not in nf
                result=dict(arm=arm,tape=tape,codes=codes,turns=turns,quotes=quotes,moves=moves,clock=duration(go,stop),
                            settled=nf['settled'],death=not nf['settled'],paid=bills,law=probs,off=miss,
                            split=[engine_ns,adapt_ns,menu_ns,pick_ns,update_ns],profile=profile)
                return result
            if not planned and mass and y not in mass:miss+=1
            s=y;f=nf
            if not keep:planned=[]
            update_ns+=NS()-at
        raise OverflowError('decision-cap')
    except Exception:
        return dict(arm=arm,error=traceback.format_exc()[-1800:],codes=codes,tape=tape,moves=moves,quotes=quotes,until=duration(go,stamp()))
def receipt(p,x,z):
    if z.get('error'):return
    seq=p(**x['request'],actions=z['tape'])
    check.history(seq[0],x['request'])
    assert seq[0]==x['f']and [v['index']for v in seq[1:]]==z['tape']
    assert seq[-1]['settled']==z['settled'] and z['death']==(seq[-1]['settled']==0)
    paid=[sum(max(0,a-b)for a,b in f['paid'])for f in seq[1:]]
    details=[f['detail'][i]for f,i in zip(seq[:-1],z['tape'],strict=True)]
    if 'moves'in z:assert z['moves']==details
    z.update(loss=sum(paid),bills=paid,drink=sum(t.startswith('DrinkPotion')for t in details),
             discard=sum(t.startswith('DiscardPotion')for t in details),hashes=[sha(raw(f))for f in seq])
def inputs(schedule):
    pool={r['rank']:r for r in preflight()};v=read(Z/f'schedule/{schedule}.json')
    sub=[pool[t['rank']]for t in v['rows']]
    assert all(key(r)==a['key']for r,a in zip(sub,v['rows'],strict=True))
    reserve=set(read(Z/'donors.gz')['reserved'])
    assert not reserve.intersection(r['donor']for r in sub)
    return v,sub,actual(sub)
def run(tag,schedule,label,arms='PWA',choose=quote0):
    bind8()
    v,sub,data=inputs(schedule)
    base=Pair()if {'P','W'}.intersection(arms)else None
    p=Life();cold=Probe('g3')
    try:
        with worker8(tag)as u:
            for j,r in enumerate(sub):
                path=f'paired/{label}/{j}.gz'
                assert not (Z/path).exists()
                x=data[r['entry']];b=base.entry(x)if base else None
                out={};order=arms[j%len(arms):]+arms[:j%len(arms)]
                for arm in order:
                    try:
                        if arm in 'PW':
                            z=base.fight(b,arm)
                        else:z=drive(p,x['request'],u,arm,choose,fast=label!='s0')
                        receipt(cold,x,z)
                    except Exception:
                        z=dict(arm=arm,error=traceback.format_exc()[-1500:])
                    out[arm]=z
                    if 'error'in z:
                        print(j,arm,z['error'][-430:])
                        if u.p.poll()is not None:u.__init__(tag)
                save(path,dict(key=key(r),label=label,schedule=schedule,tag=tag,order=order,results=out))
                print(j,r['rank'],[(name,q.get('loss'),round(q.get('clock',{}).get('wall',0)/1e6,2))for name,q in out.items()],timestamp(),flush=True)
    finally:p.close();cold.close()
if __name__=='__main__':run(*sys.argv[1:])
