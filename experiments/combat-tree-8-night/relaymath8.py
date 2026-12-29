"""Research dispatch on public act and room, with all original outer decisions intact."""
from run8 import *
from dev8 import SCOUT
class Mixed(Host):
    def __init__(self,tag,cfg):
        super().__init__(tag)
        self.service=None
        if cfg.get('math'):
            self.service=subprocess.Popen([sys.executable,'-B','-X','utf8','-u',HERE/'mathserver8.py'],stdin=-1,stdout=-1)
            self.assets=orjson.loads(self.service.stdout.readline())
            assert self.assets['tree']==digest(LOG/'combat-tree-2-night/run01/v30/full.exe')
    def dispatch(self,request,seed,cfg):
        req=dict(seed=seed,prefix=request['prefix']);start=time.perf_counter_ns()
        link=None
        if self.service and request['act']==1 and request['enc'][1]in ('Weak','Normal'):
            self.service.stdin.write(orjson.dumps(req)+b'\n');self.service.stdin.flush()
            link=orjson.loads(self.service.stdout.readline())
            if not link.get('pass_to_native'):
                if link.get('error')or link['off']:return dict(gap='e58-validation',math=link)
                y=self.ask(**req,tape=link['tape'])
                if 'gap'in y:return dict(y,math=link)
                assert link['settled']==y['hp']and link['death']==(not y['won'])
                assert [sum(max(0,h-g)for h,g in r['paid'])for r in y['rows']]==link['paid']
                assert len(link['law'])==len(y['rows'])and all(0<x<=d for x,d in link['law'])
                return dict(y,math=link,dispatch_ns=time.perf_counter_ns()-start)
        y=self.ask(**req,cfg=cfg)
        return dict(y,scope=link,dispatch_ns=time.perf_counter_ns()-start)
    def close(self):
        if self.service:
            self.service.stdin.close()
            assert self.service.wait()==0
        super().close()
def demo(tag,label,first,n,base):
    rows=registry('dev')
    ss=attach()
    key=f'mixedDev/{label}'
    cfg=SCOUT|base|dict(math=True)
    lock=dict(tag=tag,cfg=cfg,at=now(),first=first,n=n,code=pins(),exe=digest(binary(tag)))
    if not (OUT/key/'spec.json').exists():save(key+'/spec.json',lock)
    prev=get(key+'/spec.json')
    assert all(prev[k]==lock[k]for k in ('tag','cfg','first','n','exe'))
    count=Counter();start=time.perf_counter()
    try:
        with closing(Mixed(tag,cfg))as host:
            for i in range(first,first+n):
                name=f'{key}/{i:04}.gz'
                if (OUT/name).exists():continue
                guard()
                try:
                    a=fresh(ss,host,rows[i],cfg)
                    save(name,orjson.dumps(a))
                    w=a['world'];last=w['ov_fights'][-1]
                    count[a['status']]+=1;count['entered']+=int(last['entry']['act']==2)
                    count['fights']+=len(a['fights'])
                    count['math']+=sum('math'in f['result']for f in a['fights'])
                    if i%8==7 or i==first or not a['valid']:info(label,i+1,count,round(time.perf_counter()-start,2))
                except Exception:
                    save(f'incidents/{time.time_ns()}.json',dict(phase='mixed',i=i,error=traceback.format_exc(),tag=tag));raise
    finally:ss.lab.close()
if __name__=='__main__':demo(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),json.loads(sys.argv[5]))
