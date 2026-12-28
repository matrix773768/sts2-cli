"""DEV only, price early roots at full action depth separately from the suggested menu."""
from scan7 import *
def sub(s):
    n=sum(s[i]for i in [3,4,5,60,236]);return n
def counts(i,k):
    q=get(f'scan/{i}-{k}.gz');r=group('pilot')[i]
    out=[]
    for label in ['12','58']:
        v=q['games'][label]
        oldrows=old.roots(v)
        for j,h in enumerate(oldrows):
            s=h['s'];ms=v['T'][j][16]/1e6
            band=next(y['band']for y in q['work']if [int(label),j]in y['on'])
            m=band['O'][0]
            a=next((u for u in band['R']if u[20]==u[21]),None)
            out.append(dict(i=i,k=k,enc=r['enc'],budget=int(label),step=j,hp=sub(s),acts=h['n'],
                closing=0 if not a else a[1],saved=ms,old=v['T'][j][6]/1e9,price=band['ns']/1e6,cheap=m[1]==m[2]==0,
                first=v['T'][j][3],final=sum(z[3]for z in v['T'][j:]),nodes=m[4],L=m[1],U=m[2]))
    return out
def detail():
    pins();data=[x for i in range(24)for k in range(8)for x in counts(i,k)]
    out=[]
    for b in [12,58]:
        for level in (0,1,2,3):
            for n in [20,36,50,1000]:
                u=[x for x in data if x['budget']==b and x['hp']<=n and x['closing']==level]
                if not u:continue
                out.append(dict(b=b,level=level,hp=n,stops=len(u),free=sum(t['acts']>1 for t in u),zero=sum(t['cheap']for t in u),
                    charge=sum(t['first']for t in u),avg=mean(t['nodes']for t in u),ms=sum(t['saved']for t in u),dp_ms=sum(t['price']for t in u)))
    table('SCAN.csv',out);save('scanbook.gz',data)
    print([k for k in out if k['b']==58 and k['hp']==1000])
def run():
    pins();a=group('pilot');st=elapsed();workers=5
    (OUT/'reference').mkdir(exist_ok=True)
    def task(w):
        with pilot.serve('c')as p:
            for i in range(w,24,workers):
                r=a[i];seen={}
                for k in range(8):
                    q=get(f'scan/{i}-{k}.gz')
                    assert q['entry']==r['entry'] and q['key']==limit_key(r,k)
                    dest=f'reference/{i}-{k}.gz'
                    if (OUT/dest).exists():continue
                    out=[]
                    for label in ('12','58'):
                        v=q['games'][label];rs=old.roots(v);budget=int(label)
                        turn=1;indices=[]
                        for j,t in enumerate(v['T']):
                            if rs[j]['n']>1 and not rs[j]['only']and not rs[j]['win']and turn>=2:indices.append(j)
                            turn+=rs[j]['turn']
                        if not indices:continue
                        def extra(j):
                            s=rs[j]['s']
                            return sub(s)<=47 and v['T'][j][6]>0
                        todo={indices[0]:'early'}
                        close=next((j for j in indices if extra(j)),None)
                        if close!=None:todo[close]=('both'if close==indices[0]else 'closer')
                        for j,kind in todo.items():
                            u=rs[j];s=u['s']
                            cached=tuple(s)
                            if cached not in seen:
                                seen[cached]=probe(p,r,6,s)
                            broad=seen[cached]
                            # Reproduce the incumbent first and force its whole commitment before providing future optimal freedom.
                            v6=pilot.game(p,r,0,pilot.config('P',36000,1,4,820,2,0),log=1,state=s,budget=budget)
                            assert u['idx']==v6['T'][0][5]
                            z=next(iter(v6.get('A6',[])),None)
                            if z:assert [u['path'],u['l'],u['c']]==z[2:5]
                            l,h=broad['O'][0][1:3]
                            lo=z[7]if z else u['c']*Q;hi=z[8]if z else INF
                            assert l<=h and lo<=hi and l<=hi
                            out.append(dict(label=label,step=j,kind=kind,exact=l==h,improvable=lo>h,
                                same=l==hi,price=v['T'][j][6],n=u['n'],hp=sub(s),b=broad,f=v6,old_L=lo,old_U=hi,
                                local=v6['T'][0][4]==1,root_word=u['path'],root_len=u['l']))
                    save(dest,dict(i=i,k=k,items=out))
                print(i,len(seen),round(elapsed()-st,1))
    with ThreadPoolExecutor(workers)as pool:list(pool.map(task,range(workers)))
def summary():
    data=[]
    for i in range(24):
        for k in range(8):
            for u in get(f'reference/{i}-{k}.gz')['items']:
                p=u['b']['O'][0]
                data.append(dict(i=i,k=k,b=int(u['label']),step=u['step'],hp=u['hp'],type=u['kind'],menu=u['n'],
                    whole=p[4],root_lower=str(F(p[1],Q)),root_upper=str(F(p[2],Q))if p[2]!=INF else '',
                    old_lower=str(F(u['old_L'],Q)),old_upper=str(F(u['old_U'],Q))if u['old_U']!=INF else '',
                    gap=str(F(u['old_L']-p[2],Q))if u['improvable']else '',exact=int(u['exact']),same=int(u['same']),local=int(u['local'])))
    table('DEVROOM.csv',data)
    for b in (12,58):
        for j in ('early','closer'):
            t=[z for z in data if z['b']==b and z['type']in ('both',j)]
            print(b,j,len(t),sum(z['exact']for z in t),sum(z['same']for z in t),sum(bool(z['gap'])for z in t),sum(z['local']for z in t))
if __name__=='__main__':
    for name in sys.argv[1:]:globals()[name]()
