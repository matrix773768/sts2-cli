"""Matched controller runs with isolated resident workers; rotate order before the first receipt."""
from brief import *
from resume import stamp
import traceback
ARMS=['P','T','own','shared','plain','pool','flat']
def roster(group):return dev() if group=='pilot'else ref.roster('test')
def order(group,j):
    x=ARMS.copy()
    shuffle=random.Random(700706+j//14);shuffle.shuffle(x)
    k=j%7
    y=x[k:]+x[:k]
    return y[::-1]if (j//7)%2 else y
def answer(group,j,m):
    return f'{group}/{m}-{j}.gz'
def owner(m):
    return m if m in ('P','T')else 'g8'
def code(m):
    if m=='P':return 'W-safe@192'
    return binary('confirm1' if m=='T'else 'g8')
def worker(kind):
    start()
    with ExitStack()as s:
        h=s.enter_context(closing(port.api.pv.Verify() if kind=='P'else port.Host('confirm1'if kind=='T'else 'g8',math=False)))
        if kind=='g8':
            c=s.enter_context(closing(Quick()))
            # The remote timer already charges the auxiliary server and its processes.
            port.processes.remove(c.p)
        relay.send(dict(ready=kind,when=now()))
        for raw in sys.stdin.buffer:
            group,j,arm,key=orjson.loads(raw)
            try:
                guard()
                assert kind==owner(arm)
                r=roster(group)[j]
                t0=time.perf_counter_ns()
                root=port.base(r,h.probe)
                build=time.perf_counter_ns()-t0
                if kind=='P':
                    v=h.original(root);result=dict(result=v,cfg=dict(cap=192),bin=code(arm),r=r)
                elif kind=='T':
                    v=port.run(h,root,r,{},True)['result'];assert v['backend']=='native'
                    result=dict(result=v,cfg=be.ten.get('freeze.json')['cfg'],bin=code(arm),r=r)
                else:
                    rule=rule8('r8',arm)
                    result=bind(play_one,TAG=TAG)(h,c,r,root,rule);v=result['result']
                    assert v['backend']=='native'and result['bin']==code(arm)
                assert v['proof']and v['settled']>=0 and v['won']==(v['settled']>0)
                result.update(group=group,j=j,arm=arm,when=now(),entry=root['frame']['board']['hp'],
                    enc=root['frame']['enc'],wall_prepare=build)
                sha=put(key,result)
                relay.send(dict(status='ok',sha=sha,wall=v['whole'],cpu=v['cpu']+result.get('worker_cpu',0)))
            except Exception as exc:
                failure=dict(status='technical',arm=arm,group=group,when=now(),error=str(exc),stack=traceback.format_exc(),j=j)
                put('issue/'+key,failure)
                relay.send(dict(status='technical',error=str(exc)[-320:]))
                break
class Service:
    receive=relay.Channel.receive
    def __init__(self,kind):
        self.p=subprocess.Popen([sys.executable,'-u','-B',__file__,'service',kind],stdin=-1,stdout=-1)
        assert self.receive()['ready']==kind
    def request(self,*v):
        self.p.stdin.write(orjson.dumps(v)+b'\n');self.p.stdin.flush()
        return self.receive()
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def confirm(r,j,group,arms=ARMS):
    variants={m:data(answer(group,j,m))for m in arms if (OUT/answer(group,j,m)).exists()}
    for m,record in variants.items():
        assert record['r']==r and record['bin']==code(m)
        t=record['result']
        if owner(m)=='g8':
            assert record['cfg']['rule']==rule8('r8',m)
            if 'T'in variants:
                changes=validate(t,variants['T']['result']);assert len(changes)<=1
        if group=='pilot':
            orig=old('anchor/'+m,r) if m in ('T','P')else data(f'r8/{m}-{j}.gz')['result']
            assert all(t[k]==orig[k]for k in ('tape','settled','won','fees','drink','paid')),(m,j)
            if m!='P':assert orig['log']==t['log']
    assert len({v['entry']for v in variants.values()})<=1
def registration():
    safe()
    assert len(rows(DOC/'BRIEF.csv'))==602
    check();population=roster('native')
    plans={m:rule8('r8',m)for m in ARMS if owner(m)=='g8'}
    assert len(population)==105 and len({x['i']for x in population})==32
    aux=dict(actors={m:code(m)for m in ARMS},brief=binary(AUX),repricing=binary('reval'))
    assign=dict(population=population,arms=ARMS,plans=plans,bin=aux,orders=[order('native',j)for j in range(105)])
    put('cohort.gz',assign)
    stamp('LOCK-NATIVE',dict(primary='G8 own, terminal utility from actual POR with candidate-conditioned multi-target pricing and guarded T prefixes',
        baseline='T native confirm1',panels='105 transfer episodes, 32 donor clusters, 9999 paired bootstrap; post-registration, no tuning',
        rule='NATIVE.md',arms=ARMS,params=plans,review=HAND),
        [OUT/'cohort.gz',OUT/'build/g8/pin.json',OUT/'build/gshort/pin.json',SRC/'build/reval/pin.json',SRC/'intake.json',
         DOC/'BRIEF.csv',DOC/'NATIVE.md',DOC/'R8-TOTAL.csv',DOC/'POLICY.md',DOC/'SHORT.md',DOC/'UNCERTAINTY.md'])
def run_panel(group,n,low=0):
    assert group in ('native','pilot','repeat')
    guard(True)
    pop=roster(group)
    if group!='pilot':
        frozen=data('cohort.gz')
        assert digest(OUT/'cohort.gz')==read(DOC/'LOCK-NATIVE.json')['hashes'][(OUT/'cohort.gz').relative_to(R.parent).as_posix()]
        assert pop==frozen['population']and ARMS==frozen['arms']and frozen['bin']['brief']==binary(AUX)
        assert frozen['plans']=={m:rule8('r8',m)for m in ARMS if owner(m)=='g8'}
        assert frozen['orders']==[order('native',j)for j in range(105)]
    pool={}
    try:
        for j,r in enumerate(pop[:n]):
            if j<low:continue
            z=order('native'if group!='pilot'else group,j)
            if group=='repeat':z=z[::-1]
            for m in z:
                if now()>=HAND:return
                key=answer(group,j,m)
                if (OUT/key).exists()or(OUT/('issue/'+key)).exists():continue
                guard()
                who=owner(m)
                if who not in pool:pool[who]=Service(who)
                t=pool[who].request(group,j,m,key)
                if t['status']!='ok':
                    print('technical',j,m,t['error'],flush=True)
                    pool.pop(who).close()
                    if group=='pilot':raise AssertionError()
                    continue
                assert digest(OUT/key)==t['sha']
            confirm(r,j,group)
            print(group,j,now(),round(ram()/1.e9,1),flush=True)
    finally:
        for h in pool.values():h.close()
if __name__=='__main__':
    if sys.argv[1]=='service':worker(sys.argv[2])
    elif sys.argv[1]=='register':registration()
    else:run_panel(sys.argv[1],*map(int,sys.argv[2:]))
