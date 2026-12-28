"""Natural prefixes. Choose roots before seeing any continuation price."""
from native5 import *
def point(i,j,e,off,kind,cap,tickets,role,audit=False):
    act=e[1]
    assert role in ('tune','fit')or (OUT/'lock.json').exists()
    return dict(off=off,j=j,act=act,enc=e[2][0],room=e[2][1],hp=e[3],cap=cap,
                select=number('select5',i,off),tickets=[number(kind,role,i,off,k)for k in range(tickets)],audit=audit)
def plan(i,tag,kind,cap,kt,audit=False):
    v=get(f'arrival/{tag}/{i}.gz')
    r=registry()[i]
    assert r['seed']==v['seed']
    ps=[]
    if not v.get('fights'):return []
    for j,e in enumerate(v['fights']):
        if e[2] is None or e[2][1]=='Special':continue
        if e[1]==1 and e[2][1] not in ('Boss','Elite') and number('rare1',i,j)%4:continue
        ps.append(point(i,j,e,e[0],kind,cap,kt,r['role'],audit))
        for u,o,turn in v['turns']:
            if j!=u or o==e[0]:continue
            if (turn<=5 and e[1]==3) or (turn<=7 and number('seg5',i,o)%3==0) or (turn==2 and e[2][1]=='Boss'):
                ps.append(point(i,j,e,o,kind,cap,kt,r['role'],audit))
    return sorted(ps,key=lambda x:x['off'])
def question(i,tag,ps):
    x=get(f'prefix/{i}.gz');v=get(f'arrival/{tag}/{i}.gz')
    return dict(actions=(x['actions']+v['ext'])[:ps[-1]['off']],points=ps,cmd='gather',seed=x['seed'])
from functools import lru_cache
@lru_cache(None)
def registry():return get('native-registry.gz')['rows']
def produce(tag,shelf,begin,end,step,cap,kt,audit=0,arr='arrive'):
    p=start(tag);c=Counter();s=elapsed()
    for i in range(begin,end,step):
        guard()
        if 'error'in get(f'prefix/{i}.gz'):c['prefix']+=1;continue
        path=f'{shelf}/{i}.gz'
        if (OUT/path).exists():continue
        ps=plan(i,arr,shelf,cap,kt,bool(audit))
        if not ps:c['none']+=1;continue
        q=question(i,arr,ps)
        t=elapsed()
        try:v=ask(p,q)
        except ValueError as err:
            v=dict(error='panic',why=str(err),rows=[])
            print('error',i,str(err)[:340])
            close(p);p=start(tag)
        save(path,dict(request=q,response=v,tag=tag,seconds=elapsed()-t))
        if 'error'in v:c[v['error']]+=len(ps)
        for a,b in zip(ps,v['rows']):
            if 'error'in b:c[b['error']]+=1;continue
            c['roots'+str(a['act'])]+=1
            for row in b['rows']:
                c[row['kind']]+=1;c['labels']+=1
        if i%10==0:print(i,round(elapsed()-s,3),c['labels'],flush=True)
    print(c,round(elapsed()-s,2))
    assert close(p)==0
if __name__=='__main__':produce(*sys.argv[1:3],*map(int,sys.argv[3:]))
