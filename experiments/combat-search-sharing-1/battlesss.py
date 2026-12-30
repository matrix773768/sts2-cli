"""Native from-entry evaluation. No recorded action is passed to a competing player."""
from onliness import *

def run(group,phase,tag,plan,entries,receipt,lane,total,root=True):
    check();num=Counter()
    with ExitStack()as ctx:
        checkup=ctx.enter_context(closing(api.pv.Verify()))
        hosts={a:ctx.enter_context(closing(Client('b7'if a=='b7'else tag)))for a in plan}
        for i,r in enumerate(entries):
            if i%total!=lane:continue
            file=f"native/{phase}/{r['id']}.gz"
            if (OUT/file).exists():
                assert get(file)['receipt']==receipt
                continue
            guard()
            donor=api.pv.from_p2(checkup.probe,'dev',(r['i'],r['j']))
            q=req(r)
            assert q==api.hdr(donor['prefix'])
            prior=OUT/'base'/(r['id']+'.gz')
            order=list(plan)
            if root:order.append('P')
            random.Random(39390+i//2).shuffle(order)
            if i%2:order.reverse()
            results={}
            for name in order:
                if name=='P':
                    s=checkup.original(donor)
                    x=dict(result=s,ns=s['whole'],status='complete')
                else:
                    cfg=plan[name]
                    with apply(cfg):
                        x=hosts[name].fight(q,take=name=='b7',fuel=580*cfg['budget'])
                    if name=='b7':
                        if prior.is_file():
                            old=read(prior)
                            assert old['status']==x['status']
                            if 'result'in x:assert old['result']['tape']==x['result']['tape']
                        else:save('base/'+prior.name,orjson.dumps(x))
                        x.pop('roots',None)
                    if x['status']=='complete':checkup.independent(donor,x['result'])
                if x['status']=='complete':
                    try:num.update(validate(orjson.loads(orjson.dumps(x))))
                    except Exception:
                        save(f'debug/{time.time_ns()}-{name}.gz',orjson.dumps(x));raise
                    num['ok']+=1
                    if phase.startswith('smoke'):
                        assert cold.physical_replay(checkup.probe,q,x['result'])==donor['frame']
                else:
                    num['gap']+=1
                    info('gap',r['id'],name,x.get('failed'),str(x.get('trace',''))[-240:])
                results[name]=x
            arms={x['result']['arm']for k,x in results.items()if k!='P'and 'result'in x}
            assert len(arms)<=1
            if arms=={'M'}:
                assert len({tuple(x['result']['tape'])for x in results.values()if x.get('result',{}).get('arm')=='M'})==1
            save(file,orjson.dumps(dict(tag=tag,receipt=receipt,r=r,entry=donor['prefix']['entry'],
                enc=donor['prefix']['enc'],order=order,runs=results)))
            num['fights']+=1
            if num['fights']in(1,5)or num['fights']%15==0:info(phase,lane,num['fights'],r['id'],num['ok'],num['gap'])
    info('worker',lane,num['fights'],num['ok'],num['gap'])
def main(tag,group,phase,names,count,lane,total):
    if group=='held':
        from lockss import locked
        frozen=locked();names=list(frozen['combat'])
        assert tag==frozen['tag'] and phase==frozen['phase'] and int(count)==0
        plan={n:frozen['configs'][n]for n in names}
        receipt=digest(OUT/'freeze.json')
    else:
        names=names.split(',')
        plan={n:registry()[n]for n in names};receipt=sha(raw(plan))
    entries=panel(group)
    if int(count):entries=entries[:int(count)]
    run(group,phase,tag,plan,entries,receipt,int(lane),int(total))
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(int(a[-1]),'worker',*a[:-1])
    elif cmd=='worker':main(*a)
    else:raise ValueError(cmd)
