"""Matched resident clocks. Reference processes have no link to the autonomous controller."""
import time
BIRTH=time.perf_counter_ns()
from play7 import *
def tell(x):print('#7#'+json.dumps(x,separators=(',',':')),flush=True)
def gettree():
    setup()
    prev.live.binary=old.fac.live_bin
    cfg=get(L/'combat-tree-10/run01/freeze.json')['cfg']
    return port.Host('confirm1',math=True),cfg
def worker(label,binary,group,side,options):
    cases=panel(group)
    warm=panel('f6pilot')[0]
    modes=options.split(',')
    if side=='T':
        h,tree=gettree()
    elif side=='P':
        setup();h=pv.Verify();assert h.cfg==PC
    else:
        params={v:version(v)for v in modes if v not in ('P','T')}
        h=launch(binary)
    with closing(h):
        ready=tick()
        import torch
        headers=dict(side=side,elapsed=ready-BIRTH,threads=[torch.get_num_threads(),torch.get_num_interop_threads()])
        tell(headers)
        for msg in sys.stdin:
            if msg.strip()=='exit':break
            key,arm=msg.split();i=int(key)
            r,b=cases[i]if i>=0 else warm
            guard()
            target=W/label/arm/(r['id']+'.gz')if i>=0 else W/label/'warm'/(arm+'.gz')
            assert not target.exists()
            t=tick()
            try:
                if side in ('T','P'):
                    assert arm==side
                    root=entry(r,h.probe);assert root['prefix']==b
                    start=tick()
                    if side=='T':
                        z=h.play(root,tree)
                        save=dict(case=r,b=b,mode=arm,cfg=tree,control=z)
                    else:
                        z=h.original(root)
                        save=dict(case=r,b=b,mode=arm,cfg=PC,result=h.test,control=z)
                    assert z['proof']and z['won']==(z['settled']>0)
                    save['offline_ns']=tick()-start-z['whole']
                    save['input_ns']=start-t
                    log(target,save)
                    answer=[r['id'],arm,round(z['whole']/1e9,5),z['settled'],z.get('backend','safe192')]
                else:
                    assert arm not in ('T','P')
                    answer=run1(h,r,b,arm,params[arm],target)
                tell([answer,tick()-t])
            except Exception as exc:
                log(H/'failures'/label/(arm+'-'+r['id']+'.json'),dict(error=str(exc)[:700],clock=state()))
                raise
        if side in ('P','T'):
            headers.update(host=h.dir.name,loaded=h.c.lab.proc_events)
        else:headers.update(identity=h.identity(),modes=params)
        log(H/'matches'/label/(side+'.json'),headers)
    tell('done')
def match(label,binary,group,options,reverse=False):
    rev=bool(int(reverse))
    pulse('start'+label,True)
    cases=panel(group);modes=options.split(',')
    side={m:m if m in ('P','T')else 'E' for m in modes}
    pending=[]
    for i,(r,b)in enumerate(cases):
        j=i%len(modes);order=modes[j:]+modes[:j]
        if (i//len(modes))%2:order=order[::-1]
        pending.extend((i,m)for m in order)
    if rev:pending.reverse()
    assert len(modes)==len(set(modes))
    def recv(p):
        while True:
            line=p.stdout.readline()
            if not line:raise RuntimeError(('worker',p.pid,p.poll()))
            if line.startswith('#7#'):return json.loads(line[3:])
            print(line.strip()[:142],flush=True)
    def ask(p,s):
        p.stdin.write(s+'\n');p.stdin.flush()
        return recv(p)
    def completed(i,m):
        return (W/label/m/(cases[i][0]['id']+'.gz')).exists()
    prior=sum(completed(i,m)for i,m in pending)
    assert prior==0
    start=tick();work={};seq=[]
    with ExitStack()as ctx:
        for s in sorted(set(side.values())):
            p=ctx.enter_context(subprocess.Popen([sys.executable,'-B','-X','utf8',str(X/'matches7.py'),'worker',label,binary,group,s,options],
                stdin=-1,stdout=-1,text=True,encoding='utf8',cwd=X))
            ctx.callback(p.stdin.close)
            work[s]=p
        for s,p in work.items():print('ready',s,recv(p),flush=True)
        for m in modes:ask(work[side[m]],'-1 '+m)
        for n,(i,m)in enumerate(pending):
            if n%40==0:pulse('work'+label)
            when=tick()-start
            result,duration=ask(work[side[m]],str(i)+' '+m)
            assert result[:2]==[cases[i][0]['id'],m]
            seq.append((n,i,m,when,duration,result))
            if (n+1)%len(modes)==0:print(label,i,[a[-1][1:4]for a in seq[-len(modes):]],flush=True)
        for s,p in work.items():
            assert ask(p,'exit')=='done'
            assert p.wait()==0
    log(H/'matches'/label/'order.json',dict(binary=binary,group=group,order=seq,reverse=rev,total=tick()-start,when=pulse('finish'+label)))
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(*sys.argv[2:])
    else:match(*sys.argv[1:])
