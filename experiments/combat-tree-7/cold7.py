"""Replay every executed tape in the unmodified v35p binary. No table or tree hot state reused."""
from match7 import *
def source(v):
    i=take(v);return v['T'][i][4]if i!=None else 0
def triggered(v):return source(v)in (1,5,6)
def certinfo(v):
    s=source(v)
    if s==6:
        z=v['J'][-1];return z[5],z[8],z[9]
    if s:
        z=v['J7'][-1];return z[11],z[16],z[17]
    return 0,0,0
def plan7(name,cfg):
    arm,b,m=cfg
    if arm=='dual':return exact_low()
    if arm=='modest':return adaptive()['low']
    if arm=='rank':return rank_plan()
    if arm=='speed':return adaptive()['fast']
    if arm=='early':return adaptive()['skip']
    if arm.startswith('c:'):return child.scope(child.plans7()[arm[2:]][0])
    raise ValueError(name)
def validate(name,v,cfg,c):
    identity,b,m=cfg
    assert old.check(v) and not v.get('F') and not v.get('F7')
    h=take(v)
    if identity in ('dual','legacy'):validjoint(v)
    elif identity.startswith('i:'):
        assert h==None and len(v['Z7'])==len(v['T'])
        for z in v['Z7']:
            assert z[6]<=z[1]and z[7]+z[8]<=z[6]+1 and z[10]==z[9]
        c['scripts']+=sum(r[6]for r in v['Z7'])
    else:check(v)
    if identity.startswith('c:'):
        assert len(v.get('C7',[]))==(len(v['T']) if h==None else h)
        for z in v.get('C7',[]):assert z[8]<=z[7]<=z[5] and z[9]<=z[12]
        c['chance']+=sum(z[7]for z in v.get('C7',[]))
    for j in v.get('J',[]):
        assert j[12]<=R6PLAN[1]and j[20]==0 and j[5]<=j[6]and j[1]<=R6PLAN[2]
        if j[4]:assert h==j[0]and j[4]==1 and source(v)==6 and j[5]>j[8]
        c['menu_requests']+=1
    if v.get('J7'):
        z=plan7(name,cfg);jj=Counter()
        for j,a in zip(v['J7'],v['M7'],strict=True):
            jj[j[1]]+=1
            cap=z[j[1]]
            assert cap>0 and a[2]<=cap and a[17]==j[23]<=z[7] and jj[j[1]]==j[5]<=z[9]
            assert a[:2]==j[:2] and j[15]<=j[16] and j[9]<=j[10]<=j[11]
            assert j[24]==4294967295 and bool(j[2])!=bool(j[3])
            if j[2]:assert h==j[0]and j[17]<j[24]
            c['new_requests']+=1;c['shadow_calls']+=a[17]
    if h!=None:
        lo,hi,worst=certinfo(v)
        assert hi<INF and sum(t[3]for t in v['T'][h:])<=worst
        if source(v)==3:assert not (set(flat(dict(T=v['T'][h:])))&(DRINK|DROP))
        else:assert hi<lo
        c['strict' if triggered(v)else 'exact']+=1
    assert v['B'][0][3]==sum(a in DRINK for a in flat(v))
def sample(z,roster,ix):
    q=get(destination(ix));i,k,key,w,e=z['grid'][ix];r=roster[i]
    assert [q[u]for u in ('pos','i','k','key','world','entry')]==[ix,i,k,key,w,e]
    assert q['wave']==int(k>=4)+int(k>=16)
    assert w==r['master']and e==r['entry'] and key==makekeys(r,k,'locked')
    assert list(q['games'])==rotate(z['comparisons'][q['wave']],ix)
    return q,r,key
def subset(ix,name,q):
    if ix%113==0 or ix==511:return True
    clan=name.split('-')[0]
    if name in ('E-B','J51-B','J173-B'):
        return any(triggered(x)for k,x in q['games'].items() if k.startswith(clan+'-'))
    return False
def run():
    z=lock();n=completed();roster=past('pool.gz');at=elapsed();marks=Counter()
    dest=OUT/'cold'/f'v{n}'
    def worker(w,items):
        with old.serve('v35p')as tr,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6:
            for ix in items:
                path0=dest/f'{ix}.gz'
                if path0.exists():continue
                q,r,key=sample(z,roster,ix);games=q['games'];validpairs(games);c=Counter();ds=[]
                for name,v in games.items():
                    cfg=z['program'][name];arm,b,m=cfg
                    validate(name,v,cfg,c)
                    states=trace(tr,r,key,v)
                    assert len(states)==len(v['T'])and states[0]==r['state']
                    turn=1
                    for j,(s,t)in enumerate(zip(states,v['T'])):
                        assert not won(s)and t[0]==j and t[7]==turn and t[16]==(v['T'][j+1][14]if j+1<len(states)else v['B'][0][2])
                        turn+=t[8];c['steps']+=1;c['moves']+=t[2];c['discard']+=sum(a in DROP for a in path(t))
                    c['games']+=1
                    if arm=='tree'and subset(ix,name,q):
                        x=old.play(v1,r,key,m,b)
                        assert old.tape(x)==old.tape(v)and x['B'][0][:3]==v['B'][0][:3]
                        c['alternate']+=1
                    if arm=='legacy'and (triggered(v)or ix%211==0):
                        x=pilot.game(p6,r,key,R6PLAN,name.split('-')[0])
                        assert old.tape(x)==old.tape(v) and x['B'][0][:3]==v['B'][0][:3]
                        c['legacy']+=1
                    h=take(v)
                    if h!=None:
                        s=states[h];lo,hi,worst=certinfo(v)
                        ds.append(dict(ix=ix,name=name,h=h,source=source(v),claim=[lo,hi,worst],s=s,after=states[h+1:]))
                save(path0,dict(c=c,states=ds,record=digest(destination(ix))))
                if ix%512==0:print(ix,elapsed()-at,watch())
    schedule(range(n),5,worker)
    for ix in range(n):marks.update(get(dest/f'{ix}.gz')['c'])
    assert marks['games']==sum(len(z['comparisons'][int(k>=4)+int(k>=16)])for _,k,*_ in z['grid'][:n])
    save('check/math.json',dict(count=marks,n=n,lock=digest(OUT/'lock.json')))
    print(marks)
if __name__=='__main__':run()
