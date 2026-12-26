from map3s import *
from bound_ss import basic,rage,pending,edge
import math
def chain(lab,u,enc,add,steps):
    for seed in domain('diagnostic')[:270]:
        inp=case(seed,enc,add)
        f,=lab(**inp);g=Extended(f);s=g.init
        required=Counter(t for t in steps if t!='end')
        held=Counter(v['kind']+'+'*v['level']for v in f['board']['hand'])
        if required-held:continue
        log=[]
        for name in steps:
            acts=check.compare(g,s,u,f)
            a=next((a for a in acts if g.label(a).split(':')[0].replace('Strike-reduced','StrikeIronclad')==name),None)
            if a is None:break
            idx=acts[a];nf,=lab(actions=[idx])
            y,c,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf)
            if y is None and len(log)+1<len(steps):break
            if y is not None:
                audit_vars(nf,y);check.compare(g,y,u,nf)
            log.append(dict(name=name,idx=idx,a=a,w=w,d=d,cost=c,after=list(map(str,y))if y else None,public=sha(raw(nf))))
            s=y;f=nf
        else:
            return dict(inp=inp,log=log)
    raise ValueError(steps)
def cross(lab,u):
    tasks=[
        (7,['Tremble','Inflame','TwinStrike'],['Inflame','Tremble','TwinStrike']),
        (7,['Claw','Claw+'],['Claw+','Claw','end','end']),
        (7,['Stack+'],['DefendIronclad','Stack+']),
        (0,['DingyDagger'],['Bash','DingyDagger','end']),
        (7,['ExpectAFight'],['ExpectAFight','StrikeIronclad','end']),
        (7,['StampedeCard'],['StampedeCard','end','end']),
        (7,['FightMe'],['FightMe','end','end']),
        (7,['RuptureCard','Bloodletting'],['RuptureCard','Bloodletting','end']),
        (7,['Caltrops'],['Caltrops','end','end']),
        (7,['Pyre'],['Pyre','end']),
        (7,['StoneArmor'],['StoneArmor','end']),
        (7,['Bludgeon'],['Bludgeon'])]
    out=[]
    for enc,add,steps in tasks:
        print(steps)
        r=chain(lab,u,enc,add,steps);out.append(r)
        print([(t['a'],t['w'],t['d'],t['cost'],(t['after']or [])[3:5])for t in r['log']])
    def state(i,j):return list(map(int,out[i]['log'][j]['after']))
    assert state(0,1)[3]-state(0,2)[3]==20 or state(0,1)[3]<20 and not state(0,2)[3]
    assert state(0,1)[20]==2 and state(0,1)[9]>0
    assert state(1,1)[28]==5 and state(2,1)[22]==9
    assert not state(3,0)[17] and not state(3,0)[9]
    assert state(7,1)[20]==1
    return out
def rolls(lab,u):
    out=[]
    for key in ('RipAndTear','SwordBoomerang'):
        for lv in (0,1):
            name=key+'+'*lv;row=read(Z3s/'tests/prod1.gz')[name]
            f,=lab(**row['inp']);g=Extended(f);s=g.init
            a=row['samples'][0][0];n=(3+lv if key=='SwordBoomerang'else 2)
            _,_,_,d,fan=u.step(g,s,a)
            hit=g.data[(a-1)//4][3]
            hist=Counter()
            for w,y in fan:
                assert s[3]+s[4]-y[3]-y[4]==n*hit
                j=(s[3]-y[3])//hit
                hist[j]+=w
            assert len(hist)==n+1 and all(hist[i]*2**n==d*math.comb(n,i)for i in range(n+1))
            out.append([name,d,[hist[j]for j in range(n+1)]])
    return out
def main():
    baseline();u=U3('prod');w=Unit('w');lab=Probe('g3');out={}
    try:
        for fn in (rolls,cross,basic,rage,pending,edge):
            result=fn(lab,u)if fn in (rolls,cross)else fn(u,w,lab)
            out[fn.__name__]=result;print(fn.__name__,str(result)[:130])
        put3s('tests/cross.gz',out)
    finally:lab.close();u.close();w.close()
if __name__=='__main__':main()
