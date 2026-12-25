from decide import *
from cold2 import csvrows
def main():
    refs=[(0,0,23988328),(0,0,21518616),(0,7,18226805),(0,9,9360691),(0,10,26626560),(0,10,15239352),(7,0,17997609)]
    refs+=[(0,a,s)for s,a1 in [(39149756,7),(26626560,6),(27282665,6)]for a in [0,a1]]
    rows=[];lab=Lab();q=DP();branches=[]
    for i,a,s in refs:
        obj=read(rawfile(i,a,s));n=seed(s,i,a)
        for r in read(decision(i,a)):
            if r['master']!=s:continue
            arm=r['arm'];u=obj[arm];v=lab(seed=n,init=True,actions=u['tape'])
            assert sha(raw(v))==r['digest']
            for j,p in enumerate(r['log']):
                g,h,b,e,d=p['start'];g,h,b=map(tuple,(g,h,b))
                path=tuple(p['act'])
                rows.append(dict(master=s,seed=n,deck=DECKS[a],root=r['root'],arm=arm,loss=r['loss'],win=r['win'],segment=j+1,offset=p['off'],indices=show(map(str,u['tape'][p['off']:p['off']+len(path)])),enemy_hp='/'.join(map(str,g[1:3])),hand=hand(h),bag=hand(b),energy=e,guard=d,actual=show(path),pick=show(p['opt']),ties='|'.join(map(show,p['ties'])),paid_model=p['paid'],V=p['value'],regret=p['lo'],pool=p['pool'],chosen_score=p['score'],best_opt_score=p['top']))
                if arm=='P'and not j and a in (9,10)and s in (9360691,26626560):
                    c,ns,den,_=boundary(a,g,h,b,e,d,path)
                    total=F(c)
                    for _,gg,bb,hh,ee,dd,w in ns:
                        l,u1,m,k,paid,_,opts,_=q.call(1,a,10,gg,bb,hh,ee,dd,True)
                        assert l==u1;total+=w*F(l)/den
                        branches.append(dict(master=s,deck=DECKS[a],draw=hand(sub(hh,change(h,4,-1))),weight=F(w,den),optimal='|'.join(show(t)for t,(_,ll,uu)in opts.items()if uu==l),value=l,observed=tuple(r['log'][1]['start'][1])==hh))
                    assert total==F(p['value'])
    lab.close();q.close()
    table('EXAMPLES',rows);table('BRANCH',branches)
    findings={}
    for a in [0,6]:
        data=read(decision(0,a))
        assert all(left['digest']==right['digest']for left,right in zip(data[::2],data[1::2]))
        sample=data[::2];rec=[]
        for j in range(max(len(r['log'])for r in sample)):
            m=[r['log'][j]for r in sample if len(r['log'])>j and r['log'][j]['hit']=='miss']
            rec.append(dict(turn=j+1,n=len(m),per_fight=float(sum((F(p['lo'])for p in m),F(0))/len(sample)),available=sum(p['pool']=='opt'for p in m),all_more_S=sum(p['act'].count('S0')>max(k.count('S0')for k in p['ties'])for p in m),lower_score=sum(p['score']>p['top']for p in m)))
        findings[DECKS[a]]=rec
    print(findings);put(OUT/'focus.json',findings)
if __name__=='__main__':main()
