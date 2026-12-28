"""Compare caching only vs adaptive inner candidate requests."""
from stride import *
import clust2
TAG='v28a'
def selections():
    return {k:search(w=3,d=7,group=g,cost=100000,mode=m)for k,m,g in [
        ('shared',25,4),('light',26,4),('extra',27,4),('wide',28,4),('trigger',29,4),('heavy',30,4),
        ('hint',31,4),('light_dp',26,8),('trigger_dp',29,8),('cycle3',34,4)]}
def smoke(label=TAG):
    tests=[]
    with service(label)as h,service('v27')as base:
        for r in rootset(['5777','30210','4658','163','17986','27010','21450']):
            x=r['rank']
            c=search(3,7,4,35000,10)
            a=quote2(base,r,c,33);b=quote2(h,r,c,33)
            for k in ['F','M','L','U']:assert a[k]==b[k]
            if x in ['5777','30210','17986']:
                config=replace(c,fuel=0,depth=2)
                a=quote2(h,r,config,38)
                b=quote2(h,r,replace(config,mode=25),38)
                assert not decode(b)['failed']and decode(b)['finished']==1
                for k in ['N','O','F','M','L']:assert a[k]==b[k]
                print(x,b['J2'][0][:3])
                tests.append(dict(rank=x,retained=b['J2'][0],digest=sha(raw(b['O']))))
            for mode in (26,30,31):
                c2=replace(c,mode=mode)
                d=quote2(h,r,c2,37)
                assert d['U'][-1][8]==decode(d)['quote']
                l=sum(u[0]==5 for u in d['U'])
                print(x,mode,l,d['J2'][0],flush=True)
                for i in range(len(d['M'])):dist2(d,i)
    save(label+'/search-test.json',tests)
def trial(label=TAG):
    shoot(selections(),label,'bough','tune',6)
    brief('bough','tune','BOUGH')
def live(label=TAG):
    spec=get('range1/lock.json')
    print(spec['how'],spec['prefix'],spec['skip'])
    t=selections()
    grid={a:t[a]for a in ['shared','light','extra','trigger','heavy','trigger_dp','cycle3']}
    collect('range2',label,grid,rootset(),spec['how'],7,spec['stream'],prefix=spec['prefix'],skip=spec['skip'])
def paired():
    donor={r['rank']:r['donor']for r in rootset()}
    clust2.write('range2',donor,['D1','single'],'BOUGH-LIVE',extra=['range0','range1'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
