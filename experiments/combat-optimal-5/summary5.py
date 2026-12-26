from opt import *
def data(tag,arms):
    d=J/'dev'/tag
    return [(i,a,[read(d/k/f'{seed(s,i,a)}.gz')for k in arms])for s,i in read(d/'plan.json')for a in DECK]
def digest(tag,arms):
    z=data(tag,arms);y=[]
    for label,test in [('All',lambda i,a:True)]+[(str(j),lambda i,a,j=j:i==j)for j in ORDER]+[('a'+str(j),lambda i,a,j=j:a==j)for j in DECK]:
        rows=[v for i,a,v in z if test(i,a)]
        p,w=[sum(x[j]['loss']for x in rows)for j in (0,1)]
        base=sum(x[0]['cpu']for x in rows)
        for arm,r in zip(arms,zip(*rows)):
            c=Counter(q['status']for x in r for q in x.get('parts',[]))
            v=sum(x['loss']for x in r);n=len(r)
            y.append(dict(group=label,arm=arm,n=n,loss=v/n,p=(p-v)/n,w=(w-v)/n,cpu=sum(x['cpu']for x in r)/1e6/n,ratio=sum(x['cpu']for x in r)/base,wall=sum(x['wall']for x in r)/1e6/n,peak=max(x.get('peak',0)for x in r),deaths=sum(x['c'].get('death',0)for x in r),retained=c['keep'],changed=c['change'],unchanged=c['same'],new=c['new'],budget=sum(sum(1 for u in p0['tries']if not u['path'])for x in r for p0 in x.get('parts',[]))))
    return y
if __name__=='__main__':
    tag,*arms=sys.argv[1:]
    z=digest(tag,arms)
    for r in z:
        if r['group']=='All':print({k:round(x,4)if type(x)==float else x for k,x in r.items()})
    for j in [*map(str,ORDER),*['a'+str(x)for x in DECK]]:
        print(j,' '.join('%s:%.2f[%.2f]'%(r['arm'],r['p'],r['ratio'])for r in z if r['group']==j and r['arm']not in 'PW'))
    print(now(),left())
