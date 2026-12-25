from evidence3 import *
from tighten import *
import numpy as np
def sample(i,a):
    return read(K/f'audit/rows/{cell(i,a)}.gz')
def signed(x):return 'positive'if x>0 else 'negative'if x<0 else 'equal'
def quantile(y):return list(map(float,np.quantile(y,[.025,.975])))
def contrast(x,r):
    return [float(x.mean()),*quantile(x[r].mean(axis=(1,2)))]
def draw(i):
    count=len(roots(i));n=[64,7,11,11,16,0,0,5][i]
    return np.arange(count)[None,:,None]*n+np.random.default_rng(310000+i).integers(n,size=(5000,count,n))
def make():
    vals=values();marg=[];pair=[];menus=[];samples=[];audit=[];candidates=[];tri=[]
    assert set(vals)==set(cases(True))
    for i in [0,1,2,3,4,7]:
        V={a:v for (j,a),v in vals.items()if j==i};r=draw(i);obs={};loss={};deaths={};clusters=None
        for a in V:
            raw0=sample(i,a)
            for arm in 'PW':
                z=sorted((x for x in raw0 if x['arm']==arm),key=lambda x:(x['root'],x['master']))
                obs[a,arm]=z
                d=[(x['root'],x['master'])for x in z]
                if clusters is None:clusters=d
                assert clusters==d and len(d)==len(set(d))==r[0].size
                loss[a,arm]=np.array([x['loss']for x in z]);deaths[a,arm]=sum(1-x['win']for x in z)
                assert i==7 or not deaths[a,arm]
            for x,y in zip(obs[a,'P'],obs[a,'W']):
                samples.append(dict(i=i,a=a,root=x['root'],master=x['master'],seed=seed(x['master'],i,a),P=x['loss'],W=y['loss'],deathP=1-x['win'],deathW=1-y['win'],same=int(x['digest']==y['digest'])))
        n=len(clusters)
        def estimate(coef):
            exact=sum(V[k]*w for k,w in coef);out={}
            for arm in 'PW':
                x=sum(loss[k,arm]*w for k,w in coef)
                p,l,u=contrast(x,r);out[arm]=p;out[arm+'_lo']=l;out[arm+'_hi']=u
                ok=not any(deaths[k,arm]for k,w in coef)
                out[arm+'_scope']='complete'if ok else 'censored'
                out[arm+'_bias']=float(exact)-p if ok else ''
                out[arm+'_bias_lo']=float(exact)-u if ok else ''
                out[arm+'_bias_hi']=float(exact)-l if ok else ''
                out[arm+'_reverse']=int(exact>0 and u<0 or exact<0 and l>0)if ok else ''
            return out
        def add(a,b,ab,group):
            x=V[a]-V[ab]
            row=dict(i=i,enc=IDS[i],group=group,have=a,take=b,after=ab,Va=V[a],Vab=V[ab],m=x,sign=signed(x),gain=float(x),clusters=n,per_root=n//len(roots(i)),**estimate([(a,1),(ab,-1)]))
            marg.append(row)
        for a in ([1,2,4]if i==7 else range(1,7)):add(0,a,a,'B'if i==7 else 'first')
        if i==7:continue
        if not i:add(0,28,28,'replication')
        for ab in range(7,28):
            a,b=[j+1 for j in COMB[ab]]
            for x,y in sorted({(a,b),(b,a)}):add(x,y,ab,'second')
            aa=COMB.index((a-1,a-1));bb=COMB.index((b-1,b-1))
            cap=V[a]+V[b]-V[0];I=cap-V[ab]
            pair.append(dict(i=i,enc=IDS[i],a=a,b=b,ab=ab,deck=DECKS[ab],V0=V[0],Va=V[a],Vb=V[b],Vab=V[ab],ga=V[0]-V[a],gb=V[0]-V[b],mb=V[a]-V[ab],ma=V[b]-V[ab],cap=cap,forced=int(cap<0),I=I,interaction=float(I),sign=signed(I),aa_minus_ab=V[aa]-V[ab],bb_minus_ab=V[bb]-V[ab],n=n,**estimate([(a,1),(b,1),(0,-1),(ab,-1)])))
        for a in range(1,7):
            for subset in (['three','all']if a==1 else ['all']):
                ids={0:a,**{b:COMB.index(tuple(sorted((a-1,b-1))))for b in ([1,4]if subset=='three'else range(1,7))}}
                means={k:V[x]for k,x in ids.items()}
                best=min(means.values());winners=[k for k,c in means.items()if c==best]
                gap=sorted(means.values())[1]-best
                for k,x in ids.items():
                    summary=dict(i=i,have=a,menu=subset,option=k,choice='skip'if not k else CARDS[k-1],after=x,value=V[x],cost=float(V[x]),best='|'.join(map(str,winners)),next_gap=gap,regret=V[x]-best,n=n)
                    for arm in 'PW':
                        avg={b:loss[j,arm].mean()for b,j in ids.items()};chosen=[b for b,z in avg.items()if z==min(avg.values())]
                        summary[arm+'_best']='|'.join(map(str,chosen))
                        summary[arm+'_mean']=avg[k]
                        p,l,u=contrast(loss[x,arm]-loss[ids[winners[0]],arm],r)
                        summary.update({arm+'_minus_math_choice':p,arm+'_lo':l,arm+'_hi':u})
                    menus.append(summary)
                for (b,j),(c,k)in itertools.combinations(ids.items(),2):
                    y=V[j]-V[k]
                    candidates.append(dict(i=i,have=a,menu=subset,left=b,right=c,exact_left_minus_right=y,n=n,**estimate([(j,1),(k,-1)])))
        if i==0:
            for a in (29,30,31):
                ed=COMB[a]
                for b in sorted(set(ed)):
                    rest=list(ed);rest.remove(b);parent=COMB.index(tuple(rest))
                    add(parent,b+1,a,'third')
    for name,data in [('MARGINAL',marg),('PAIR',pair),('MENU',menus),('RANK',candidates),('SAMPLES',samples)]:table(name,data)
    print('tables',len(pair),len(marg),len(menus),len(samples),now())
if __name__=='__main__':make()
