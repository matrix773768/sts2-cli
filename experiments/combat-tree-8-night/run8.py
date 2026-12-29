"""Trusted physical runner. Native combat has a private state and no access to prior policy tapes."""
from carrier8 import *
class Host:
    def __init__(self,tag):
        self.tag=tag;self.exe=binary(tag)
        self.log=OUT/'stderr'/f'{time.time_ns()}.log'
        self.log.parent.mkdir(exist_ok=True)
        env=dict(os.environ,RUST_MIN_STACK='16777216')
        if 'model.a51'in get(f'native/{tag}/build.json')['files']:
            from make8 import network
            env['T8_HORIZON_MODEL']=str(network())
        with self.log.open('xb')as fp:
            self.p=subprocess.Popen([self.exe],stdin=-1,stdout=-1,stderr=fp,env=env)
    def ask(self,**q):
        guard()
        self.p.stdin.write(orjson.dumps(q)+b'\n');self.p.stdin.flush()
        line=self.p.stdout.readline()
        if not line:raise RuntimeError(self.log.read_text('utf8',errors='replace')[-900:])
        return orjson.loads(line)
    def close(self):
        self.p.stdin.close();self.p.wait()
        if self.p.returncode:info('host error',self.p.returncode)
PILOT=dict(width=6,samples=2,turns=2,reopen=2)
def fresh(ss,host,z,cfg):
    fights=[];seed=z['seed']
    def play(request):
        start=request['prefix']
        if start is not None:
            assert len(start)==request['step']
            if hasattr(host,'dispatch'):answer=host.dispatch(request,seed,cfg)
            else:answer=host.ask(seed=seed,prefix=start,cfg=cfg)
            fights.append(dict(offset=len(start),result=answer))
            if 'gap'in answer:
                save(f'incidents/gap-{time.time_ns()}.gz',orjson.dumps(dict(offset=len(start),version=host.tag,request=dict(seed=seed,prefix=start),cfg=cfg,r=answer)))
                return -1
        r=fights[-1];step=request['step']-r['offset'];record=r['result']['rows'][step]
        assert request['key']==record['k']
        return record['a']
    a=run(ss,seed,play);w=a['world']
    for b,e in zip(fights,w['ov_fights'],strict=True):
        assert b['offset']==e['step']
        result=b['result']
        if 'gap'in result:continue
        f=result['entry']
        assert (f['act'],f['floor'],f['enc'][:2])==(e['entry']['act'],e['floor'],[e['enc'],e['room']])
    if a['valid']:
        for b,e in zip(fights,w['settled'],strict=True):
            v=b['result']
            assert e['hp']==v['hp']and e['win']==v['won']and e['potions']==v['drinks']
            assert [item[1]for item in e['actions']]==[r['a']for r in v['rows']]
    a.update(fights=fights,version=host.tag,cfg=cfg)
    return a
def demo(tag,first,n):
    assert get('control.json')['pin']==digest(binary('relay2'))
    rows=registry('dev')
    ss=attach()
    try:
        with closing(Host(tag))as host:
            for i in range(first,first+n):
                name=f'dev/{tag}/{i:04}.gz'
                if (OUT/name).exists():continue
                guard()
                try:
                    a=fresh(ss,host,rows[i],PILOT)
                    save(name,orjson.dumps(a))
                    w=a['world'];last=w['ov_fights'][-1]
                    info('NATURAL',i,a['status'],last['entry']['act'],last['room'],len(w['settled']),round(a['wall']/1e9,2))
                except Exception:
                    save(f'incidents/{time.time_ns()}.json',dict(phase='dev',i=i,error=traceback.format_exc(),tag=tag));raise
    finally:ss.lab.close()
if __name__=='__main__':demo(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
