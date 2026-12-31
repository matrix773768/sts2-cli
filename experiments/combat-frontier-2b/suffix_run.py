"""One independent T continuation for a partial promise. Only its current-turn actions are returned."""
from pulse_run import *
import relay
TAG='g7b'
def proposal(host,r,query):
    at=query['step'];options=query['options'];base=options[query['anchor']][0]
    t0=time.perf_counter_ns();cpu=port.clock()
    root=port.base(r,host.probe)
    paths=[];prefix=None;public=None;menu=None
    for idx in query['refs']:
        word=options[idx][0]
        req=dict(at=at,ticket=query['key'])
        if word!=base:req.update(rule=dict(mode='reprice',at=at,anchor=base,word=word))
        x=port.run(host,root,r,req,False)['result']
        current=strip(point(x,at))
        relay.closefloat(current['options'],options)
        assert current['salt']==query['salt']and current['best']==query['anchor']
        if prefix is None:prefix=x['tape'][:at];public=x['public'];menu=current
        assert public==x['public']and menu==current
        assert x['tape'][:at+len(word)]==prefix+word
        stop=next((z[0]for z in x['log']if z[0]>at and z[1]>query['turn']),len(x['tape']))
        assert stop>=at+len(word)
        paths.append(dict(idx=idx,tail=x['tape'][at+len(word):stop],receipt=x))
    return dict(query=query,prefix=prefix,paths=paths,public=public,prior=menu,cpu=port.clock()-cpu,wall=time.perf_counter_ns()-t0)
def worker():
    start()
    with closing(port.Host('reval',math=False))as host,closing(port.Paired())as probe:
        host.paired=probe
        relay.send(dict(boot=binary('reval')))
        for line in sys.stdin.buffer:
            r,q=orjson.loads(line)
            guard()
            relay.send(proposal(host,r,q))
class Links(relay.Channel):
    def __init__(self):
        self.p=subprocess.Popen([sys.executable,'-u','-B',__file__,'worker'],stdin=-1,stdout=-1)
        assert self.receive()['boot']==binary('reval')
        import poextra
        old=poextra.Quotes.respond
        def fetch(owner,raw):
            query=raw.get('por_keys',{}).get('look10',{})
            if query.get('comparison'):return self.reply(query)
            return old(owner,raw)
        poextra.Quotes.respond=fetch
    def reply(self,query):
        self.p.stdin.write(orjson.dumps([self.r,query])+b'\n');self.p.stdin.flush()
        obj=self.receive();assert obj['query']==query
        self.log.append(obj)
        return [p['tail']for p in obj['paths']]
    def finish(self,x):
        for obj in self.log:
            at=obj['query']['step'];q=point(x,at)
            assert obj['prefix']==x['tape'][:at]and strip(q)==obj['prior']
            if 'guard7'not in q['resource']:
                assert q['resource']['status'].endswith('gap')
                continue
            ack=q['resource']['guard7']
            assert ack['need']==obj['query']['refs']==[r['idx']for r in obj['paths']]
            for a,u in zip(ack['evidence'],obj['paths'],strict=True):
                i,h,total,used,cols,new=a
                assert len(u['tail'])>=total>=used>=0 and h>0 and cols>0
                assert i==u['idx'] and new==q['options'][i][0]+u['tail'][:used]
        return dict(probes=self.log,worker_cpu=sum(s['cpu']for s in self.log))
def defrule(v,m):
    if v=='r7all':return dict(settings(m,'r6all'),probes=12)
    if v=='r7':return dict(settings(m,'r6'),probes=6,limit=1)
    raise ValueError(v)
def play_one(h,link,r,root,rule):
    link.start(r,rule)
    cfg=dict(rule=rule)
    x=port.run(h,root,r,cfg,False)['result']
    return dict(when=now(),r=r,cfg=cfg,result=x,bin=binary(TAG),**link.finish(x))
def batch(v,n,arms,lane=0,total=1):
    start()
    with closing(port.Host(TAG,math=False))as h,closing(Links())as link:
        for j,r in enumerate(dev()[:n]):
            if j%total!=lane:continue
            t=old('anchor/T',r);root=port.base(r,h.probe)
            for arm in arms:
                rule=defrule(v,arm)
                key=f'{v}/{arm}-{j}.gz'
                if (OUT/key).exists():
                    q=data(key);assert q['cfg']['rule']==rule and q['bin']==binary(TAG)
                    continue
                guard()
                o=play_one(h,link,r,root,rule);x=o['result'];notes=validate(x,t)
                if rule.get('shadow'):assert not notes
                put(key,o)
                print(v,j,arm,sum(len(r['paths'])for r in link.log),len(notes),x['settled']-t['settled'],round(x['whole']/1e9,2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker()
    else:batch(sys.argv[1],int(sys.argv[2]),sys.argv[3].split(','),*map(int,sys.argv[4:]))
