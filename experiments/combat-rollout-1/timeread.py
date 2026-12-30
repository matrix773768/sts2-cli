"""Time audit only. Reverse arm order, freeze every workload and require the same tape."""
from fightro import *
import lockro
def repeat(lane,total):
    lock=lockro.locked('arc')
    with ExitStack()as ctx:
        verify=ctx.enter_context(closing(api.pv.Verify()))
        hosts={m:ctx.enter_context(closing(Client('broad'if m=='G8'else 'arc')))for m in lock['methods']}
        for i,r in enumerate(entries('retest')):
            if i%int(total)!=int(lane):continue
            path=f"retime/{r['id']}.json"
            if (OUT/path).exists():continue
            orig=get(f"native/live/{r['id']}.gz")
            root=api.pv.from_p2(verify.probe,'dev',(r['i'],r['j']))
            q=req(r);assert q==api.hdr(root['prefix'])
            timing={}
            for name in orig['order'][::-1]:
                u=orig['runs'][name]['result']
                if name=='P':
                    y=verify.original(root);ns=y['whole']
                else:
                    with environment(**lock['methods'][name]):x=hosts[name].fight(q)
                    assert x['status']=='complete'
                    y=x['result'];ns=x['ns']
                    assert [z['s']['j'] for z in y['rows'] if z['s']]==[z['s']['j'] for z in u['rows']if z['s']]
                assert all(u[k]==y[k]for k in ['won','settled','tape','paid'])
                timing[name]=ns
            info('timed',r['id'])
            save(path,dict(r=r,hash=digest(OUT/f"native/live/{r['id']}.gz"),times=timing))
def table():
    all_=[]
    for r in entries('retest'):
        a=get(f"retime/{r['id']}.json")['times']
        b=get(f"native/live/{r['id']}.gz")['runs']
        for k,v in a.items():
            all_.append(dict(id=r['id'],method=k,primary=b[k]['ns']*1.e-6,check=v*1.e-6,
                   ratio_check=v/a['P'],ratio_first=b[k]['ns']/b['P']['ns']))
    export('RETIME.csv',all_)
    for m in a:
        rows=[x for x in all_ if x['method']==m]
        info(m,statistics.mean(z['check']for z in rows),sum(z['ratio_check']>20 for z in rows))
if __name__=='__main__':
    if sys.argv[1]=='run':lanes(3,'work')
    elif sys.argv[1]=='work':repeat(*sys.argv[2:])
    else:table()
