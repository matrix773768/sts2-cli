"""Conditional diagnostics only. Price the two forced commitments, also request an independent full-root bound."""
from verify6 import *
def review(p,alt,base,tr,rows,q,name,j):
    arm,var=name.split('-');r=rows[q['i']];rd=Reader(alt,r)
    v=q['games'][name];at=j[0]
    ss=prior.replay(tr,r,q['key'],v);x=tuple(ss[at])
    root=old.roots(old.play(base,r,0,*CONF[arm],flags=9,state=x))[0]
    assert root['idx']==j[2]
    route0=root['a'][j[2]][19:21];route1=root['a'][j[3]][19:21]
    assert route1==v['T'][at][1:3] and route0==[root['path'],root['l']]
    if not any(h[4]for h in v['T'][:at]):assert q['games'][arm+'-B']['T'][at][1:3]==route0
    full=prior.band(p,r,x,6);o=full['O'][0]
    cache={};charge=0
    ids={};sums=[]
    def price(route,i):
        nonlocal charge
        path=list(route[0].to_bytes(route[1],'little'))
        c,d,law=rd.segment(x,path);L=U=F(c);links=[];openmass=0
        for s,w in sorted(law.items(),key=lambda t:-t[1]):
            if s not in ids:ids[s]=len(ids)
            if s not in cache:
                if won(s):h=[Q,0,0,1,0,0,0]
                elif charge<3800000:
                    y=prior.band(p,r,s,5 if len(law)<100 else 3)
                    h=y['O'][0];charge+=h[4]
                else:h=[Q,0,INF,0,0,0,0]
                cache[s]=h
            h=cache[s];links.append([ids[s],w])
            L+=F(w*h[1],d*Q)
            if h[2]==INF:openmass+=w
            else:U+=F(w*h[2],d*Q)
        if not openmass:assert L<=U and o[1]<=Q*U
        return dict(route=path,fee=c,d=d,n=len(law),mass=str(F(openmass,d)),l=str(L),u=str(U)if not openmass else '',links=links)
    a=price(route0,j[2]);b=price(route1,j[3])
    l=F(a['l'])-F(b['u'])if b['u']else None
    h=F(a['u'])-F(b['l'])if a['u']else None
    if None not in (l,h):assert l<=h
    if l!=None and l>0:result='better'
    elif h!=None and h<0:result='worse'
    elif l==h==0:result='equal'
    else:result='open'
    original=root['a'][j[3]][9]
    brief=dict(pos=q['pos'],arm=name,enc=r['enc'],step=at,turn=v['T'][at][8],source='proof'if j[4]==1 else 'estimate',
        before=j[2],after=j[3],old_static=root['a'][j[2]][9]/1e9,new_static=original/1e9,
        corrected_old=j[28]/1e9,corrected_new=j[29]/1e9,actions=root['n'],cost0=a['fee'],cost1=b['fee'],law0=a['n'],law1=b['n'],
        l0=a['l'],u0=a['u'],missing0=a['mass'],l1=b['l'],u1=b['u'],missing1=b['mass'],
        min_gain=str(l)if l!=None else '',max_gain=str(h)if h!=None else '',result=result,work=charge,
        root_L=str(F(o[1],Q)),root_U=''if o[2]==INF else str(F(o[2],Q)),root_nodes=o[4],online=j[12],
        saved=q['games'][arm+'-B']['B'][0][0]-v['B'][0][0])
    return dict(root=root,x=x,z=[a,b],states=list(ids),bounds=[cache[s]for s in ids],full=full,brief=brief)
def run():
    lock();rows=get('pool.gz');tasks=[];results=[]
    for i in range(512):
        q=get(f'math/{i}.gz')
        for name,v in sorted(q['games'].items()):
            if name.split('-')[1]in ('P','H','T'):
                tasks.extend((i,name,j)for j in v.get('J',[]) if j[4]in (1,3))
    def local(worker):
        with serve(TAG)as p,old.serve('v1',MODELS)as base,old.serve('v35p')as tr,ref()as alt:
            for pos,name,j in tasks[worker::3]:
                f=f'price/{pos}-{name}-{j[0]}.gz'
                if not (OUT/f).is_file():
                    a=review(p,alt,base,tr,rows,get(f'math/{pos}.gz'),name,j);save(f,a)
                b=get(f)['brief'];print(pos,name,b['result'],b['l0'],b['u0'],b['l1'],b['u1'])
    with ThreadPoolExecutor(3)as pool:list(pool.map(local,range(3)))
    for pos,name,j in tasks:results.append(get(f'price/{pos}-{name}-{j[0]}.gz')['brief'])
    table('REPRICE.csv',results)
if __name__=='__main__':run()
