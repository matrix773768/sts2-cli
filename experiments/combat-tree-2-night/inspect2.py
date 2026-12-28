from scout import *
from collections import defaultdict
def rich(host,row,arm):
    key=f"detail/{row['rank']}-{arm}.gz"
    if not (OUT/key).exists():
        v=quote2(host,row,handle(arm),47)
        assert [q for q in v['F']if q[0]==0]==get(f"scout/{row['rank']}-{arm}.gz")['F']
        save(key,v)
    return get(key)
def code(a):return list(a[2].to_bytes(a[3],'little'))
def maps(v):
    n={i:(d,j,h,k,l)for i,d,j,h,k,l in v['N']}
    a=defaultdict(list);o=defaultdict(list)
    for f in v['F']:a[f[0]].append(f)
    for f in v.get('O',[]):o[f[0],f[1]].append(f)
    return n,a,o
def pursue(v,j,key):
    n,a,o=maps(v)
    i=next(t[2]for t in o[0,j] if t[3]==key)
    if i<0:return print('Different boundary')
    print('pending',[(u[0],u[1],*u[2:5],u[5:26])for u in v['P']if u[0]==i])
    for c in a[i]:
        k=c[1];print('*'if k==n[i][1]else' ',i,k,code(c),c[4:8],c[8]/1e9,c[10]/1e9)
        for w in o[i,k][:4]:
            h=w[2];print('  ',w[3],w[4]/1e12,w[5]/1e9,w[14]/1e9,('end'if h<0 else [(code(r),r[4:8],r[-1]/1e9)for r in a[h]]))
if __name__=='__main__':
    idx=sys.argv[1]
    r=oldrows()[idx];print(r['enemy'],r['cards'],r['pots'])
    with service('v1')as h:
        for method in ['D2','P32']:
            v=rich(h,r,method)
            pursue(v,*map(int,sys.argv[2:]))
