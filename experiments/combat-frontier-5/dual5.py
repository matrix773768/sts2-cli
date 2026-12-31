"""Blocking command channels keep two resident policies idle except for their own turn."""
import time
begin=time.perf_counter_ns()
from drive5 import *

def say(x):print('@'+json.dumps(x),flush=True)
def worker(side,name,inputs,tag):
    jobs=get(HOST/(inputs+'.gz'))
    load=tick()
    if side=='r':
        setup()
        h=pv.Verify()
        assert h.cfg==PC
        lab=h.c.lab
    else:
        h=Host(tag)
        lab=h.lab
    ready=tick()
    import native22,order_co
    import torch
    identity=dict(start=load-begin,load=ready-load,threads=[torch.get_num_threads(),torch.get_num_interop_threads()],
        routes={k:digest(Path(sys.modules[k].__file__))for k in ('native22','order_co','live_co','poextra','popack','paired','act2_proof')if k in sys.modules},
        weights={k:lab.live.arena.tensor_id(l.sc.model)for k,l in lab.live.nv.LAB.lanes.items()})
    with closing(h):
        say([ready-begin,identity['threads']])
        for text in sys.stdin:
            if text.strip()=='done':break
            i,m=text.split()
            r,b=jobs[int(i)]
            guard()
            if side=='r':
                assert m in 'ru'
                entry=prefix(r,h.probe)
                assert entry['prefix']==b
                start=tick()
                proof=h.original(entry)
                t=h.test
                extra=dict(offline=tick()-start-round(t['wall']*1e9),receipt=proof)
            else:
                assert m in 'cpsv'
                t=h.fight(b,int(m=='p'))
                extra={}
            if m not in 'uv':
                record(W/name/m/(r['id']+'.gz'),dict(case=r,b=b,result=t,**extra))
            say([m,r['id'],t['world']['settled'][0]['hp'],round(t['wall'],4)])
        if side=='r':
            identity.update(processes=lab.proc_events,host=h.dir.name,modules={k:m.__file__ for k,m in sys.modules.items()if str(R)in str(getattr(m,'__file__',''))})
        else:identity.update(h.identity())
        record(HOST/(name+side+'.json'),identity)
    say(['closed'])
def paired(name,inputs,tag,scope):
    guard(True)
    if inputs=='locked':
        freeze=get(D/'FROZEN.json')
        for f,h in freeze['files'].items():assert digest(R.parent/f)==h,f
        deps=get(ASSETS/'deps.json')
        for root,key in [(R,'code'),(A,'assets')]:
            for f,h in deps[key].items():assert digest(root/f)==h,f
        assert get((HOST if tag.startswith('cold')else ASSETS)/('clean'if tag.startswith('cold')else 'build')/tag/'input.json')['inputs']==deps['src']
    assert not (W/name).exists()
    jobs=get(HOST/(inputs+'.gz'))
    def recv(child):
        while True:
            s=child.stdout.readline()
            if not s:raise RuntimeError((child.args,child.poll()))
            if s.startswith('@'):return json.loads(s[1:])
            print(s[:180])
    def send(proc,txt):
        proc.stdin.write(txt+'\n');proc.stdin.flush()
        return recv(proc)
    start=tick()
    seq=[]
    with ExitStack()as ctx:
        children={}
        for side in 'rc':
            p=ctx.enter_context(subprocess.Popen([sys.executable,'-B','-X','utf8',str(X/'dual5.py'),'--worker',side,name,inputs,tag],
                text=True,encoding='utf8',stdin=-1,stdout=-1,cwd=X))
            ctx.callback(p.stdin.close)
            children[side]=p
            print('ready',side,recv(p),flush=True)
        def visit(i,m):
            guard()
            p=children['r'if m in 'ru'else 'c']
            t=tick()
            answer=send(p,f'{i} {m}')
            assert answer[0]==m
            seq.append([t-start,tick()-t,*answer])
        for m in 'uv':visit(0,m)
        for i,(r,_)in enumerate(jobs):
            for m in ('rc'if (i+int(tag.startswith('cold')))%2==0 else 'cr'):visit(i,m)
            print(seq[-2][3:],seq[-1][3:],flush=True)
        if scope=='full':
            for i in range(len(jobs)):visit(i,'p')
            for i in reversed(range(len(jobs))):visit(i,'s')
        for p in children.values():
            assert send(p,'done')==['closed']
            assert p.wait()==0
    record(HOST/(name+'-order.json'),dict(wall=tick()-start,order=seq))
if __name__=='__main__':
    if sys.argv[1]=='--worker':worker(*sys.argv[2:])
    else:paired(*sys.argv[1:])
