from play3 import *
def check():
    lab=Lab();folder=K/'swap';host.boot(folder/'runtime')
    results=[]
    for s,i,k,h in read(K/'design.json')['reverse']:
        for a,ed in enumerate(COMB):
            if len(ed)!=2 or ed[0]==ed[1]:continue
            assert tuple(deck(a))==tuple([5,4,1,1]+[list(reversed(ed)).count(j)for j in range(6)])
            for rev in range(2):
                n=seed(s,i,a,rev);f=lab.start(n);snap(a,f,rev)
                g=origin(i,a,f);assert rid(g)==k
                for arm in 'PW':
                    w,z=host.play(n,arm)
                    assert w['world']==n and w['audit_root_public']['board']==f['board']
                    v=lab(seed=n,init=True,actions=w['tape']);ctr=Counter()
                    gg,l,hist=replay(n,v,ctr)
                    assert n//512==s and g==gg and w['por']['cap']==(192 if arm=='P'else 2816)
                    results.append(dict(s=s,i=i,a=a,reverse=rev,arm=arm,root=k,seed=n,hand=hand(counts(f['board']['hand'])),loss=l,win=ctr['win'],tape=w['tape'],path=[x[2]for x in hist],digest=sha(raw(v))))
        print(s,i,len(results),flush=True)
    lab.close();put(folder/'pairs.gz',results)
    table('REVERSE',[{k:v for k,v in r.items()if k not in ('tape','path')}for r in results])
if __name__=='__main__':check()
