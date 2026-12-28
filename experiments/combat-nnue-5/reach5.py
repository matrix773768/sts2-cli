from native5 import *
def run(tag,begin,end):
    prefix=get('native-registry.gz')['rows']
    c=Counter();issues=Counter();n=0
    p=start(tag)
    for i in range(begin,end):
        guard()
        assert prefix[i]['role']in('fit','tune')or (OUT/'lock.json').exists()
        f=f'arrival/{tag}/{i}.gz'
        if (OUT/f).exists():v=get(f)
        else:
            x=get(f'prefix/{i}.gz')
            if 'error'in x:issues['prefix']+=1;continue
            assert prefix[i]['seed']==x['seed']
            t=elapsed()
            try:
                v=ask(p,dict(cmd='arrive',seed=x['seed'],actions=x['actions']))
            except ValueError as err:
                v=dict(status='fault',why=str(err),fights=[],turns=[])
                close(p);p=start(tag)
            save(f,dict(**v,seconds=elapsed()-t,observed=len(x['actions']),seed=x['seed'],index=i))
        issues[v['status']]+=1
        c.update((a,e[1])for off,a,e,*_ in v['fights'] if e)
        if any(a==3 for _,a,*_ in v['fights']):n+=1
        if i<21 and (v['status']!='RunOver'or v['end'][0]==3):print(i,v['status'],v.get('end'),len(v.get('ext',[])),v['fights'][-1:] or v.get('why','')[:128])
    assert close(p)==0
    print('arrivals',begin,end,issues,n,c)
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
