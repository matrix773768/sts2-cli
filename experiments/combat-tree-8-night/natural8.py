"""No filtering and no retries. Sequential, rotated starts in two isolated persistent processes."""
from relaymath8 import *
from multiprocessing import get_context
from dev8 import stamp,duration
import itertools
def perf(ss,z,cfg,host):
    # Timestamp only the common physical bridge (controller plus engine and IPC).
    ticks=[];bridge=ss.lab.bridge;go=bridge.run
    def measured(*args,**kwargs):
        p=stamp()
        val=go(*args,**kwargs)
        ticks.append(duration(p,stamp()))
        return val
    start=stamp()
    bridge.run=measured
    try:
        if cfg is None:
            w,v=ss._actual(z['seed'],False)
            assert v['seed']==w['world']==z['seed']and v['outer']=='P2'and v['combat']=='ALL96-26121911'
            valid=v['verified']and v['verification']=='FULL'
            assert valid or v['verification']=='FULL-prefix'and v['status']=='ActionLimit'
            a=dict(status=v['status'],valid=valid,proof=v['proof'],signature=v['signature'],verification=v['verification'],
                od_ns=v['od_ns'],model_requests=v['model_requests'],event_choices=w['act2_fallbacks'],
                world={k:w[k] for k in ('steps','world','status','tape','settled','ov_fights','ov_end','hash','act2_milestones')})
        else:
            a=fresh(ss,host,z,cfg)
    finally:bridge.run=go
    alltime=duration(start,stamp())
    assert len(ticks)==1,len(ticks)
    a.update(online=ticks[0],complete=alltime)
    w=a['world'];assert w['steps']==len(w['tape'])and w['world']==z['seed']
    assert w['status']==a['status']
    if a['valid']:
        assert a['proof'] and len(w['settled'])==len(w['ov_fights'])
        assert a['status']in ('Death','Boss2Clear')
        assert bool(w['act2_milestones']['boss2'])==(a['status']=='Boss2Clear')
    return a
def counts(u):
    w=u['world'];last=w['ov_fights'][-1]if w['ov_fights']else None
    return dict(status=u['status'],valid=u['valid'],n=len(w['ov_fights']),clear1=bool(w['act2_milestones']['boss1']),
                boss2=any(b['entry']['act']==2 and b['room']=='Boss'for b in w['ov_fights']),
                clear2=u['status']=='Boss2Clear',ms=int(u['online']['wall']/1e6),cpu=int(u['online']['cpu']/1e6))
def process(channel,role,tag,configs,group):
    ss=None;host=None
    try:
        if role=='P':ss=init()
        else:
            ss=attach();host=Mixed(tag,configs['T'])
        roster=registry(group)
        channel.send('ready')
        while True:
            msg=channel.recv()
            if msg is None:break
            i,arm,path=msg
            try:
                z=roster[i]if i>=0 else registry('dev')[0]
                assert (arm=='P')==(role=='P')
                a=perf(ss,z,configs[arm],host)
                rec=counts(a)
                if i>=0:
                    save(path,orjson.dumps(dict(i=i,arm=arm,at=now(),donor=sha(z['master'].encode())[:16],count=rec,result=a)))
                channel.send(rec)
            except Exception:
                channel.send(dict(error=traceback.format_exc()))
    except Exception:
        channel.send(dict(error=traceback.format_exc()))
    finally:
        if host:host.close()
        if ss:ss.lab.close()
        channel.close()
class Workers:
    def __init__(self,f,group):
        self.conn={};self.running=[]
        self.arms=f['natural_order']
        try:
            ctx=get_context('spawn')
            for role in ('P','T'):
                a,b=ctx.Pipe()
                proc=ctx.Process(target=process,args=(b,role,f['tag'],f['natural_config'],group))
                proc.start();b.close()
                self.conn[role]=a;self.running.append(proc)
                y=a.recv()
                assert y=='ready',y
        except Exception:
            self.close();raise
    def close(self):
        for a in self.conn.values():
            try:a.send(None)
            except (BrokenPipeError,EOFError,OSError):pass
            a.close()
        for proc in self.running:proc.join()
        assert all(p.exitcode==0 for p in self.running)
    def call(self,i,arm,path):
        a=self.conn['P'if arm=='P'else'T']
        a.send([i,arm,path])
        x=a.recv()
        if 'error'in x:raise RuntimeError(x['error'])
        return x
def tickets(f,i):
    arms=[a for a in f['natural_order']if a!='K'or i<f.get('natural_event_count',128)]
    return list(itertools.permutations(arms))[i%math.factorial(len(arms))]
def ticket(arm,i):return f'natural/{arm}/{i:04}.gz'
def formal(start=0,stop=128,reserve=4050):
    from blind8 import locked,original
    f=locked()
    assert f['natural']==original()['natural']==128 and 0<=start<stop<=128 and reserve>=3750
    total=Counter();t0=time.time();seq=registry('natural')
    with closing(Workers(f,'natural'))as w:
        for a in w.arms:w.call(-1,a,None)
        for i in range(start,stop):
            if remain()<reserve:info('reserve natural',i,remain());break
            for a in tickets(f,i):
                path=ticket(a,i)
                if (OUT/path).exists():continue
                record=f'issued/natural/{a}/{i:04}.json'
                if (OUT/record).exists():
                    save(path,dict(i=i,arm=a,at=now(),donor=sha(seq[i]['master'].encode())[:16],interrupted=True))
                    continue
                save(record,dict(at=now(),arm=a,i=i,pin=digest(OUT/'freeze.json')))
                try:x=w.call(i,a,path)
                except Exception:
                    x=dict(at=now(),i=i,arm=a,donor=sha(seq[i]['master'].encode())[:16],error=traceback.format_exc())
                    if not (OUT/path).exists():save(path,x)
                    info('natural exception',i,a,x['error'][-240:]);raise
                total[a,x['status']]+=1
                if not x['valid']:info('gap',i,a,x['status'])
            if i%8==7:info('natural',i+1,int(time.time()-t0),total)
def demo(tag,label):
    from experiments8 import COMMON,PAIR
    f=dict(tag=tag,natural_order=['P','T','K'],natural_config={'P':None,'T':dict(COMMON,math=True),'K':dict(PAIR,math=True)})
    with closing(Workers(f,'dev'))as w:
        for i in (0,1):
            for a in tickets(f,i):
                dest=f'live_check/{label}/{i}/{a}.gz'
                if not (OUT/dest).exists():
                    x=w.call(i,a,dest);info(a,i,x)
                q=get(dest)
                if a=='P':assert q['result']['world']==get(f'p2/dev/{i:04}.gz')['world']
if __name__=='__main__':
    if sys.argv[1]=='dev':demo(*sys.argv[2:])
    elif sys.argv[1]=='run':formal(*map(int,sys.argv[2:]))
    else:raise ValueError('mode')
