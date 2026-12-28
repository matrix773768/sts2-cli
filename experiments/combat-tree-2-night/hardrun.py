"""Serial native decision protocol. Only a compact public state reaches search."""
from hardships import *
from main_tree import service,branch,partial,send,NF
from contextlib import contextmanager
from time import perf_counter_ns as now
from fractions import Fraction
@contextmanager
def observe(label):
    w=env()
    h=w.Unit8.__new__(w.Unit8)
    h.ir=w.setup('prod')
    h.shift=0;h.legacy=False;h.events=[];h.width=387
    exe=OUT/label/'service.exe'
    assert pin(exe)==get(label+'/build.json')['service']
    h.p=subprocess.Popen([exe],stdin=-1,stdout=-1)
    try:yield h
    finally:
        if h.p.poll() is None:h.close()
def quote(h,r,s,arm,limit):
    if arm.startswith('W'):
        return partial(h,r,arm,cmd='branch',current=s)
    return branch(h,r,arm,current=s,limit=limit)
def stopping(z):return z.get('settled',0) or ('Death' in z.get('stop','')) or z.get('phase')=='GameOver'
def tested(r,probe,h,u,arm,limit,log,fn=quote,enter=begin):
    w=env()
    p=r['prefix']
    from match8 import open_live
    f=open_live(probe,dict(seed=p['seed'],prefix=p['prefix'],init=True) if 'room'in p else p)
    assert {k:f[k] for k in r['frame']}==r['frame']
    log['facts']={k:v for k,v in f.items() if k not in r['frame']}
    g=enter(f)
    assert sum(c['kind']=='InfernalBlade' for c in f['deck'])<=1,'repeated generation'
    if g.count[40] or g.count[99] or 'DistilledChaos' in str(f['board'].get('potions')):
        assert u.call(g,'testqueue',g.init)==['1'],'queue.recipe'
    if (g.pp and not getattr(g,"restricted",False)) or g.count[49]:assert u.call(g,'testforce',g.init)==['1'],'force.unavailable'
    if g.x[75] and g.count[94]:
        assert {c[0] for c in g.data if c[3]}<={0,2,12,13,14,19,27,48,58},'replay and exhaust counter'
    hand=dict(code=g.code,state=g.init)
    s=g.init;curve=[];trail=[];paid=0;fee=0
    log.update(steps=trail,calls=curve,initial=hand)
    for _ in range(128):
        menu=w.compare8(g,s,u,f)
        if not trail:log['bound']=True
        at=now()
        v=fn(h,hand,s,arm,limit)
        elapsed=now()-at
        d=dict(zip(NF,v['D'][0],strict=True))
        assert not d['sampled'] and d['length']>0
        acts=list(d['word'].to_bytes(d['length'],'little'))
        curve.append(dict(index=len(trail),d=d,wall=elapsed,offers=v['F']))
        due=0
        for j,a in enumerate(acts):
            if j:menu=w.compare8(g,s,u,f)
            row=dict(s=s,a=a,index=menu[a],detail=f['detail'][menu[a]],choices=sorted(menu),turn=f['board']['turn'])
            trail.append(row)
            if s[27]==18 and (s[139]>=96 or getattr(g,"restricted",False)):
                assert a==int(u.call(g,'resolve',s)[0]) and j==0
            law_codes=(28,29) if getattr(g,"restricted",False) else (51,52)
            if (a==82 and s[29] in law_codes) or (a==87 and s[161] in law_codes):
                row['law']=list(map(int,u.call(g,'compress',s,a)))
            u.witness=None
            nf,=probe(actions=[menu[a]])
            row['frame']=nf
            if g.enemy==202 and 'board' not in nf:
                cost,_,_,den,opts=u.step(g,s,a)
                wound=sum(max(0,b-e) for b,e in nf['paid'])
                q=Fraction()
                for n,y in opts:
                    if y[79]==2 and y[5] and y[123] and not y[27]:
                        assert u.menu(g,y)==[0]
                        f2,_,_,dd,more=u.step(g,y,0)
                    else:f2,dd,more=0,1,[(1,y)]
                    for wt,z in more:
                        if z[5] and z[123]:continue
                        if cost+f2+z[138]-128*int(not z[123])!=wound:continue
                        heal=6+12*int('MeatOnTheBone' in g.rel and 2*z[123]<=z[124])
                        if nf['settled']==(min(z[124],z[123]+heal) if z[123] else 0):
                            q+=Fraction(n*wt,den*dd)
                num,den=q.numerator,q.denominator
                after=None
            else:after,wound,num,den=getattr(u,'filter_step',w.edge8)(g,s,a,u,f['board']['hp'],nf)
            assert 0<num<=den and wound==sum(max(0,b-e) for b,e in nf['paid'])
            row.update(paid=wound,num=num,den=den)
            paid+=wound;due+=wound
            if j+1==len(acts) and due+128*int(after is None and nf.get('settled',0)==0)!=d['fee']:
                # step() ends on the random edge. Auto-play settles a second,
                # mandatory charge in the native command before control returns.
                proof=getattr(u,'witness',None)
                if proof is None:
                    c,_,_,d0,outs=u.step(g,s,a)
                else:
                    assert after is not None and proof==(tuple(s),a,after,wound,Fraction(num,den))
                    c=int(u.call(g,'charge',s,a)[0])
                    assert not c
                extra=due+128*int(after is None and nf.get('settled',0)==0)-d['fee']
                assert (d['draw'] or s[79]==2) and extra>0 and due-wound+c==d['fee']
                def follow(t):
                    if t[138]==extra and (after is None or t[:138]+(0,)+t[139:]==after):return True
                    if t[243] and g.enemy==140:
                        if after is not None and after[0]!=t[0]:return False
                        assert u.menu(g,t)==[0]
                        e0,_,_,_,ts=u.step(g,t,0)
                        assert not e0 and all(not z[243] for _,z in ts)
                        return any(follow(z) for _,z in ts)
                    if t[79]!=2 or u.menu(g,t)!=[0]:return False
                    e0,_,_,_,ts=u.step(g,t,0)
                    return any(z[138]+e0==extra and (after is None or z[:138]+(0,)+z[139:]==after) for _,z in ts)
                if proof is None:assert any(follow(t) for _,t in outs)
                else:assert extra==wound and proof[-1]>0
                row['post']=extra
                due-=extra
            s=after;f=nf
            if s is None:
                assert j+1==len(acts)
                dead=(f.get('settled',0)==0)
                assert due+128*int(dead)==d['fee'],(d['fee'],due,dead)
                log.update(won=not dead,paid=paid,settled=f.get('settled'),ok=True,turns=trail[-1]['turn'])
                return
            assert s[123]==f['board']['hp']>0
            if j+1<len(acts):assert num==den and f['board']['turn']==row['turn'] and not f['board']['choice']
        assert due==d['fee'],(due,d['fee'])
    raise RuntimeError('128 segments')
def pilot(label,tag,keys,arm,limit=600,entry=begin):
    f=fresh();w=env()
    with observe(label) as u,service(label) as h:
        from life8 import Life
        probe=Life()
        try:
            for key in keys:
                if (OUT/f'{tag}/{key}-{arm}.gz').exists():continue
                r=f[key]
                v=dict(key=key,arm=arm,limit=limit,build=label,ok=False)
                at=now()
                try:tested(r,probe,h,u,arm,limit,v,enter=entry)
                except (ValueError,KeyError,TypeError,OverflowError,IndexError,AssertionError,RuntimeError,AttributeError,ZeroDivisionError,BrokenPipeError) as e:
                    v['error']=exc(e);v['trace']=traceback.format_exc()[-1400:]
                v['whole']=now()-at
                save(f'{tag}/{key}-{arm}.gz',v)
                print(key,len(v.get('steps',[])),len(v.get('calls',[])),v.get('paid'),v.get('won'),round(v['whole']/1e6,1),v.get('error',''),flush=True)
                if h.poll() is not None or u.p.poll() is not None:break
        finally:probe.close()
EL='9_5 13_4 23_3 0_2 1_5 22_2'.split()
if __name__=='__main__':
    label,tag,arm,limit,*keys=sys.argv[1:]
    if keys==['all']:keys=list(fresh())
    if keys==['elite']:keys=[k for k,r in fresh().items() if r['prefix']['room']=='Elite']
    pilot(label,tag,keys or EL,arm,int(limit))
