"""Value of frozen public policies at root 59_7, one turn at a time."""
import transfer2
from islands import *
from matron2 import root
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import time
def encoded(acts):
    return sum((a+1)<<(8*j)for j,a in enumerate(acts))
def expand(side):
    v=get(f'south/59_7-{side}.gz')
    cfg=Setup(**v['cfg'])
    assert v['build']=='v50'and v['initial']==get('south/59_7-Press.gz')['initial']
    return cfg,v
def one(h,cfg,init,seen,line):
    # A standard quote invocation. The actor is not sent reachability
    # statistics, turn numbers, observation tickets, or future states.
    s=tuple(map(int,line.split()))
    assert len(s)==387
    y=quote2(h,init,cfg,0,s)
    d=decode(y)
    assert not d['sampled']
    a=pick(dict(d=d))
    if s in seen:
        assert seen[s]['offers']==y['F']and a==pick(seen[s])
    return [encoded(a),d['quote'],d['fee'],d['m']]
def run(arm='Leaf',dst='mat-pass',tag='ml5',workers='1',end='12',maxwork='900000',repeat='0'):
    start=time.time()
    cfg,v=expand(arm)
    init=v['initial']
    seen={tuple(v['steps'][row['index']]['s']):row for row in v['calls']}
    exe=OUT/tag/'proof.exe'
    assert pin(exe)==get(tag+'/proof.json')['exe']
    prefix=f'{dst}/{arm}'
    keep(prefix+'/plan.json',dict(host=pin(executable('v50')),info=pin(HOME/'matron_eval.py'),
        cfg=asdict(cfg),oracle=pin(exe),root=sha(root()),arm=arm,
        purpose='post South developer case. Prefix through each fully covered turn. Allow resumption without replacing a single result.'))
    workers=int(workers);cost=0
    with ExitStack()as stack:
        pool=[stack.enter_context(service('v50'))for _ in range(workers)]
        tp=stack.enter_context(ThreadPoolExecutor(workers))
        p=stack.enter_context(subprocess.Popen([exe,'22','walk'],cwd=exe.parent,stdin=-1,stdout=-1))
        def distribute(j):
            return [one(pool[j],cfg,init,seen,line)for line in ids[j::workers]]
        p.stdin.write(root());p.stdin.flush()
        ids=[];turn=0;lines=[]
        try:
            for binary in p.stdout:
                if binary.startswith(b'Q '):
                    ids.append(binary[2:].rstrip());continue
                line=binary.decode().strip()
                if line.startswith('ISSUE'):
                    _,j,n=line.split();j=int(j);n=int(n)
                    assert n==len(ids) and j==turn+1
                    guard();path=OUT/prefix/f'a{j}.gz';tick=time.time()
                    resumed=path.is_file()
                    if (not resumed and cost+n>int(maxwork))or j>int(end):
                        p.stdin.write(b'stop\n');p.stdin.flush()
                        print(arm,'censored before',j,n,flush=True);continue
                    sh=sha(b'\n'.join(ids))
                    if resumed:
                        z=get(path)
                        assert z['id']==sh and len(z['rows'])==n
                        ys=z['rows']
                        checks=list(range(0,n,1 if int(repeat)else 499))
                        for idx in checks:assert one(pool[0],cfg,init,seen,ids[idx])==ys[idx]
                    else:
                        print(arm,'requests',j,n,'t',round(time.time()-start),flush=True)
                        ys=[None]*n
                        for a,calls in enumerate(tp.map(distribute,range(workers))):
                            ys[a::workers]=calls
                        elapsed=time.time()-tick
                        save(path,dict(id=sh,rows=ys,elapsed=elapsed,cpu_slots=workers))
                        cost+=n
                    turn=j;ids=[]
                    p.stdin.write((' '.join(str(r[0])for r in ys)+'\n').encode());p.stdin.flush()
                if line.startswith(('F ','A ','G ','FINAL')):
                    if line.startswith(('F ','FINAL')):print(arm,line,flush=True)
                    lines.append(line)
                    if line.startswith('F '):
                        keep(prefix+f'/f{turn}.json',line)
                    if line.startswith('FINAL'):
                        keep(prefix+'/receipt.json',lines)
            assert p.wait()==0
            keep(prefix+f'/table{turn}.json',lines)
        finally:
            if p.poll()is None:p.kill()
def group(arms='Leaf,Rotate,Press',workers='1,2,3',end='12',limit='300000,25000,25000'):
    with ThreadPoolExecutor(3)as t:
        xs=[t.submit(run,a,'mat-pass','ml5',n,end,m)for a,n,m in zip(arms.split(','),workers.split(','),limit.split(','),strict=True)]
        for task in xs:task.result()
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
