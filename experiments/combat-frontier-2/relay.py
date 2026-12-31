"""Ask a separate physical simulator to execute both complete promises.
Only two vectors of terminal HP are exposed to the online decision algorithm.
Neither the evaluation master nor any suffix of the actual fight enters the tickets.
"""
from direct_trial import *
from recheck import point,strip
import math
def strongrule(style,n=8,cap=1):
    return dict(config(style,'third'),confirm=n,checks=cap,floor=.35,risk=.45)
def public(step,k):
    # Same schedule for all entries. Separate from every repricing experiment.
    return 2**59+int(hashlib.sha256(f'F2-online-strong/v1:{step}/{k}'.encode()).hexdigest()[:14],16)
def closefloat(x,y):
    assert len(x)==len(y)
    for a,b in zip(x,y,strict=True):
        assert a[0]==b[0]and abs(float(a[1])-float(b[1]))<1.e-6 and a[2]==b[2]
def comparison(host,r,query,n):
    s=query['step']
    root=port.base(r,host.probe)
    options=query['options'];left,right=[options[query[k]][0]for k in ('anchor','challenge')]
    assert left!=right
    t0=time.perf_counter_ns();cpu=port.clock()
    pairs=[];prior=None;prefix=None
    for k in range(n):
        u=public(s,k)
        outcomes=[None,None]
        for idx in (k%2,1-k%2):
            req=dict(at=s,ticket=u)
            if idx:req['rule']=dict(mode='reprice',at=s,anchor=left,word=right)
            y=port.run(host,root,r,req,False)['result']
            header=point(y,s)
            if idx:assert header['resource']==dict(status='bound',committed=right)
            current=strip(header)
            closefloat(current['options'],options)
            assert current['best']==query['anchor'] and current['salt']==query['salt']
            if prior is None:prior=current;prefix=y['tape'][:s]
            assert prior==current and y['tape'][:s]==prefix
            word=right if idx else left
            assert word==y['tape'][s:s+len(word)]
            outcomes[idx]=dict(hp=y['settled'],life=y['won'],tape=y['tape'],steps=y['whole'],public=y['public'],last=y['last'],
                              drink=y['drink'],paid=y['paid'],trace=hashlib.sha256(orjson.dumps(y['log'])).hexdigest())
        assert outcomes[0]['public']==outcomes[1]['public']
        pairs.append(dict(env=u,data=outcomes))
    return dict(query=query,prefix=prefix,header=prior,pairs=pairs,time=time.perf_counter_ns()-t0,cpu=port.clock()-cpu)
def send(r):
    sys.stdout.buffer.write(b'FRONT4 '+orjson.dumps(r)+b'\n');sys.stdout.flush()
def child():
    verify();setup()
    live.binary=binary
    with closing(port.Host('reval',math=False))as host,closing(port.Paired())as probe:
        host.paired=probe
        send(dict(boot=binary('reval')))
        for line in sys.stdin.buffer:
            r,q,n=orjson.loads(line)
            guard()
            send(comparison(host,r,q,n))
class Channel:
    def __init__(self,tag):
        self.p=subprocess.Popen([sys.executable,'-u','-B',__file__,'child'],stdin=-1,stdout=-1)
        assert self.receive()['boot']==binary('reval')
        import poextra
        prev=poextra.Quotes.respond
        def receive_offer(owner,raw):
            m=raw.get('por_keys',{}).get('look10',{})
            if m.get('comparison'):return self.reply(m)
            return prev(owner,raw)
        poextra.Quotes.respond=receive_offer
        self.tag=tag
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
    def receive(self):
        for s in self.p.stdout:
            if s.startswith(b'FRONT4 '):return orjson.loads(s[7:])
        raise RuntimeError('missing comparison')
    def start(self,r,params):
        self.r=r;self.mode=params;self.log=[];self.stop=False
    def reply(self,q):
        if len(self.log)>=self.mode['checks']or self.stop:return None
        self.p.stdin.write(orjson.dumps([self.r,q,self.mode['confirm']])+b'\n');self.p.stdin.flush()
        record=self.receive();assert record['query']==q
        self.log.append(record)
        val=[[x['data'][j]['hp']for x in record['pairs']]for j in (0,1)]
        d=[b-a+46*(int(b>0)-int(a>0))for a,b in zip(*val,strict=True)]
        self.stop=(statistics.mean(d)>self.mode['floor']+self.mode['risk']*statistics.stdev(d)/math.sqrt(len(d)) and
                  sum(int(x>0)for x in val[1])>=sum(int(x>0)for x in val[0]))
        return val
    def finish(self,y):
        steps=[x[-1]['resource']for x in y['log']if x[-1].get('resource',{}).get('status')in ('verified','changed')]
        assert len(steps)==len(self.log)
        assert sum(u['status']=='changed'for u in steps)==int(self.stop)
        for record,event in zip(self.log,steps):
            at=record['query']['step']
            assert strip(point(y,at))==record['header'] and y['tape'][:at]==record['prefix']
            assert event['test']==[[t['data'][k]['hp']for t in record['pairs']]for k in (0,1)]
            assert y['tape'][at:at+len(event['committed'])]==event['committed']
        return dict(probes=self.log,worker_cpu=sum(x['cpu']for x in self.log))
def execute_one(host,chan,root,r,arm,settings):
    chan.start(r,settings)
    y=port.run(host,root,r,dict(rule=settings),False)['result']
    ack=chan.finish(y)
    assert y['backend']=='native'
    return dict(r=r,result=y,cfg=dict(rule=settings),binary=binary('g4'),when=now(),**ack)
def pilot4(label,n,arms,trials,cap,lane=0,count=1):
    verify();setup()
    live.binary=binary
    with closing(port.Host('g4'))as host,closing(Channel('g4'))as ch:
        for j,r in enumerate(select(n)):
            if j%count!=lane:continue
            root=port.base(r,host.probe)
            t=get('dev/anchor/T-'+r['id']+'.gz')['result']
            for mode in (arms if j%2==0 else arms[::-1]):
                key='dev/'+label+'/'+mode+'-'+r['id']+'.gz'
                rule=strongrule(mode,trials,cap)
                if (OUT/key).exists():
                    obj=get(key);assert obj['cfg']==dict(rule=rule)and obj['binary']==binary('g4')
                    continue
                guard()
                obj=execute_one(host,ch,root,r,mode,rule);v=obj['result']
                if not ch.stop:assert v['tape']==t['tape']
                save_native(key,obj)
                print(j,mode,len(ch.log),ch.stop,v['settled']-t['settled'],round(v['whole']/1e9,2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='child':child()
    else:pilot4(sys.argv[1],int(sys.argv[2]),sys.argv[3].split(','),*map(int,sys.argv[4:]))
