"""Check combination-based witness transfers, including rejections."""
from more2 import *
def designs():
    return {name+str(group):search(w=3,d=7,group=group,cost=100000,mode=mode)
        for name,mode in [('prior',36),('cert',37),('open',38),('tiny',39)]for group in [4,8]}
def check(tag='v29'):
    audit=[]
    with service(tag)as h,service(TAG)as ref:
        for r in rootset(['30210','5777','21450','4658','17986','27010','163']):
            c=search(3,7,4,50000,25)
            a=quote2(ref,r,c,33);b=quote2(h,r,c,33)
            for k in ['F','M','L','U']:assert a[k]==b[k]
            for mode in [36,37,38,39]:
                v=quote2(h,r,replace(c,mode=mode),38)
                known,attempts,success,failed,opened,edges=v['W2'][0]
                assert attempts==success+failed
                if mode>=38:assert opened>=failed
                for j in range(len(v['M'])):dist2(v,j)
                z=decode(v)
                for o in v.get('O',[]):
                    if o[2]==-2 and mode==39:assert o[13]>=250000000
                audit.append(dict(rank=r['rank'],mode=mode,count=v['W2'][0],win=z['j'],quote=z['quote']))
                if mode==38:print(audit[-1],flush=True)
    assert sum(q['count'][2]for q in audit)>0 and sum(q['count'][3]for q in audit)>0
    save(tag+'/cert.json',audit)
def trial(tag='v29'):
    shoot(designs(),tag,'certify','tune',6)
    brief('certify','tune','CERT')
def live(tag='v29'):
    spec=get('range1/lock.json')
    c=designs()
    grid={a:c[a]for a in ['prior4','cert4','open4','tiny4','open8']}
    collect('range3',tag,grid,rootset(),spec['how'],7,spec['stream'],prefix=spec['prefix'],skip=spec['skip'])
def paired():
    donor={r['rank']:r['donor']for r in rootset()}
    clust2.write('range3',donor,['D1','shared'],'CERT-LIVE',extra=['range0','range2'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
