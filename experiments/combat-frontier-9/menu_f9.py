"""192 aligned menus. Generate only from F8 public states. Settle offline in a separate process."""
from supply9 import *
from lock_f9 import MAIN
import price8,transplant8 as t
from price8 import op,pack
variants={'D0E0':(OFF,'E0',0),'D1E0':(MAIN,'E0',0),'D0E1':(OFF,'E1',0),'D1E1':(MAIN,'E1',0),'D1K':(MAIN,'K',0),
    'U3K':((3,3,3,2),'K',0),'U4K':((4,4,4,2),'K',0),'U5K':((5,5,5,2),'K',0),
    'D1online':(MAIN,'E1',6000),'D0online':(OFF,'E0',6000),'D1side':(MAIN,'E1',40000),
    'attack':(OFF,'attack',0),'shield':(OFF,'shield',0)}
def sea(turn):
    c,j=divmod(turn,3)
    return (9+2*turn if turn else 0,[13+2*c,8+8*c,0][j],0,8*int(c>0 and j==0),0)
def calendar(z,change,g,enemy):
    a=z+change;end=z+5
    first=sea(a)
    due=tuple(x if g[1+i]else 0 for i,x in enumerate(first[:2]))+first[2:]
    old=wire.sea(a)+p.scenario(dict(hp=g[1:3]),due,end-a)
    if enemy=='K':return wire.sea(end)
    if enemy=='E0':return old
    new=[sea(i)for i in range(end)]
    if enemy=='E1':return new
    return [(x[:2]+y[2:] if enemy=='attack'else y[:2]+x[2:])for x,y in zip(new,old)]
def ask(a,spec,pipe,conf):
    draw,mode,limit=conf
    z,state,words=spec
    cand=[];nodes=[];start=time.perf_counter_ns();invalid=False
    before=pipe.calls,pipe.n
    for word in words:
        actions=[op.ACT[int(u,16)]for u in format(word,'x')]
        fee,out,n,used=op.boundary(a,*state,actions)
        assert len(actions)==used
        value=float(fee);fail=False;weights=0
        for change,g,b,h,e,d,m in out:
            weights+=m
            schedule=calendar(z,change,g,mode)
            raw=wire.line(wire.DUAL,schedule,g[1:3],pack(op.active(a,g[-1])),pack(b),v=g[3:5],power=2*(g[-1]//3),
                 z=z+change,dual=True,vanish=63<<18,tail=.16,fixed=0,samples=2,limit=limit,
                 mode='cost' if change else 'visible',extra=[]if change else [pack(h),e,d,*g[8:10]])
            x=pipe.ask(config(raw,draw));nodes.append(x[1:])
            if x[0] is None:fail=True
            else:value+=x[0]*(m/n)
        assert not out or weights==n
        cand.append(None if fail else value);invalid|=fail
    ix=0 if invalid else next(j for j,u in enumerate(cand)if u<min(cand)+1e-8)
    return dict(ix=ix,values=cand,status='fallback'if invalid else 'ok',ns=time.perf_counter_ns()-start,
      calls=pipe.calls-before[0],queries=pipe.n-before[1],work=nodes)
def run():
    verify('RANK')
    for i,a in enumerate(t.CELLS8):
        dst=W/f'priced/{a}.gz'
        if dst.exists():continue
        old=get(U/f'return/{a}.gz')
        x=[(r['z'],tuple(tuple(y)if type(y)==list else y for y in u['state']),u['words'])for r,u in zip(old['rows'],old['records'],strict=True)]
        out={}
        keys=list(variants);keys=keys[i:]+keys[:i]
        with closing(Client())as pipe:
            for k in keys:
                pipe.memo.clear()
                out[k]=[ask(a,r,pipe,variants[k])for r in x]
        log(dst,dict(inputs=x,plans=out))
        print(a,sum(sum(q['ns'] for q in z)for z in out.values())/1e9,flush=True);tick('factor')
def price():
    verify('RANK')
    out=[];five=[]
    for a in t.CELLS8:
        src=get(W/f'priced/{a}.gz')
        old=get(U/f'return/{a}.gz');base=get(U/f'aligned/{a}.gz')
        sel={r['j']for r in old['rows']}
        actual={r[0]:r for r in t.load(a) if r[0] in sel}
        for i,r in enumerate(old['rows']):
            j=r['j'];_,z,s,words,_,oracle=actual[j]
            assert getstate(src['inputs'][i])==(z,s,words)
            for k,v in src['plans'].items():
                u=v[i];ix=u['ix']
                if k in ('D0E0','D0E1'):
                    check=base['values']['stress' if k=='D0E0'else 'two'][i]
                    assert len(check)==len(u['values']) and max(abs(l-r)for l,r in zip(check,u['values']))<1e-8,(a,j,k,check,u)
                if k=='D1K':assert u['values']==src['plans']['D1E1'][i]['values']
                score=float(oracle[words[ix]])
                d=dict(a=a,j=j,arm=k,regret=score,status=u['status'])
                if k in list(variants)[:5]:five.append(d)
                out.append(dict(**d,phase=r['phase'],ix=ix,word=words[ix],n=len(words),ns=u['ns'],calls=u['calls'],hits=u['calls']-u['queries'],
                  states=sum(s[0]for s in u['work']),uniqueHands=sum(s[3]for s in u['work'])))
    table('ALIGNED',five);table('DIAG',out)
    audit=subprocess.check_output([sys.executable,'-B',W/'brief/f9_factor_check.py',R,D/'ALIGNED.csv'])
    log(D/'FACTOR.json',json.loads(audit))
    for k in variants:
        y=[r for r in out if r['arm']==k];q=[r['regret']for r in y]
        print(k,round(st.mean(q),6),sum(a>=3 for a in q),sum(r['status']=='fallback'for r in y),round(sum(r['ns']for r in y)/1e9,3))
def getstate(x):
    z,s,w=x
    return z,tuple(tuple(y)if type(y)==list else y for y in s),w
if __name__=='__main__':(run if sys.argv[1]=='run'else price)()
