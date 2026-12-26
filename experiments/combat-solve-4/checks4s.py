from jobs4s import *
from fractions import Fraction
def trace(p,u,group,actions,enc=7,only=False):
    for seed in domain('diagnostic')[:160]:
        inp=case(seed,enc,group);f,=p(**inp)
        inhand=[c['kind']+'+'*c['level']for c in f['board']['hand']]
        if set(group)-set(inhand):continue
        if only and sum(c['card_type']=='Attack'for c in f['board']['hand'])!=1:continue
        g=Extended(f);s=g.init;log=[]
        for name in actions:
            acts=check.compare(g,s,u,f)
            a=next((a for a in acts if g.label(a).split(':')[0]==name),None)
            if a is None:break
            m=u.step(g,s,a);counter=list(map(int,u.call(g,'meters',s)));idx=acts[a]
            nf,=p(actions=[idx])
            y,c,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf)
            if y is not None:check.compare(g,y,u,nf)
            log.append(dict(a=a,label=name,idx=idx,life=c,w=w,d=d,before=list(map(str,s)),next=list(map(str,y))if y else None,
                after=sha(raw(nf)),support=len(m[-1]),meter=counter))
            f=nf;s=y
        else:
            print(group,[(v['label'],v['w'],v['d'],v['support'])for v in log])
            return dict(inp=inp,seq=log)
    raise ValueError(group)
def exact(g,s,a,u):
    # Independent rational target tree. Single-stage A10 slug or crawler actions without player procs.
    slot=(a-1)//4
    k,lv,_,base,_,_=g.data[slot]
    assert k in (43,121)and g.enemy in (7,107,110)
    hits=3+lv if k==43 else 2
    damage=base+s[20]+s[42];n=len(g.hp)
    expect=Counter()
    def walk(hp,sh,left,weight):
        opts=[j for j,h in enumerate(hp)if h>0]
        if not left or not opts:
            expect[tuple(hp+sh)]+=weight
            return
        scale=70 if g.enemy==110 and hp[0]and s[31]else 75 if s[18]else 100
        for j in opts:
            h=hp.copy();b=sh.copy()
            factor=(6+s[143]+s[150])if s[9+j]else 4
            v=damage*scale*factor//400
            h[j]=max(0,h[j]-max(0,v-b[j]));b[j]=max(0,b[j]-v)
            walk(h,b,left-1,weight/len(opts))
    walk(list(s[3:3+n]),list(s[6:6+n]),hits,Fraction(1))
    _,_,_,d,rows=u.step(g,s,a);actual=Counter()
    for w,y in rows:
        actual[tuple(y[3:3+n]+y[6:6+n])]+=Fraction(w,d)
        if g.enemy==107:
            kills=sum(s[3+j]>0 and not y[3+j]for j in range(n))
            if any(y[3:6])and kills:assert y[47]==1 and y[16]==s[16]+kills*5
    assert expect==actual and sum(actual.values())==1,(g.enemy,expect,actual)
    return len(expect),sum(1 for _,y in rows if any(q and not h for q,h in zip(s[3:6],y[3:6])))
def run():
    auth4()
    u=Engine('candidate');old=U3('prod');p=Probe('g3');out={}
    try:
        for k in ['SwordBoomerang','RipAndTear']:
            r=trace(p,u,['RageCard',k],['RageCard',k])
            f,=p(**r['inp']);g=Extended(f);t=r['seq'][-1];s=tuple(map(int,t['before']))
            assert t['next'][22]=='3'and u.step(g,s,t['a'])==old.step(g,s,t['a'])
            r['rational']=exact(g,s,t['a'],u);out[k]=r
            r=trace(p,u,['StampedeCard',k]+['DefendIronclad']*4,['StampedeCard','end'],only=True)
            assert r['seq'][-1]['meter'][5]and r['seq'][-1]['meter'][2]
            out['force'+k]=r
        for group in [['Rampage']*4,['Headbutt','StampedeCard'],['SwordBoomerang','StampedeCard']]:
            inp=case(domain('diagnostic')[2],7,group);f,=p(**inp);g=Extended(f)
            z=combo(f,u.ir)[0];ok=u.call(g,'testforce',g.init)
            if 'Rampage'in group:assert 'joint.instance'in z and 'joint.effects'in z
            else:assert 'auto-play'in z and ok==(['0']if 'Headbutt'in group else ['1'])
            print(group,z,ok);out['reject.'+group[0]]=dict(inp=inp,gap=z,force=ok)
        put4s('controls.gz',out)
    finally:u.close();old.close();p.close()
if __name__=='__main__':run()
