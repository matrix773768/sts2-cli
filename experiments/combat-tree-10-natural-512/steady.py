"""Short sessions for the existing frozen worker executables under the same job limit."""
from playrun import *
def jobs(mode):
    verify();locked()
    if mode=='deployed':
        # 16 independent index strides, each 32 games. Official worker checks its own pin.
        for j in range(16):
            yield (f'L-{j}',[str(HOME/'official.py'),'worker',str(j),'16'])
        return
    assert mode=='remaining'
    q=[]
    for m in 'TP':
        todo=[]
        for i in range(512):
            if (OUT/slot('paired',m,i)).is_file():continue
            assert not (OUT/f'issued/paired/{m}/{i:04}.json').exists(),('incomplete',m,i)
            todo.append(i)
        if not todo:continue
        chunks=(len(todo)+27)//28
        for j in range(chunks):
            rows=todo[j*len(todo)//chunks:(j+1)*len(todo)//chunks]
            assert 1<=len(rows)<=28
            q.append((len(rows)*(1.25 if m=='T'else 1.),m,rows))
    for _,m,rows in sorted(q,reverse=True):
        start,end=rows[0],rows[-1]+1
        yield (f'{m}-{start}-{end}',[str(HOME/'playrun.py'),'worker','paired',m,str(start),str(end),'1'])
def main(mode,parallel):
    assert 1<=parallel<=5
    pending=list(jobs(mode));active={};errors=[]
    info('batches',len(pending),mode,parallel)
    while pending or active:
        for p in list(active):
            if p.poll()is not None:
                log=active.pop(p)
                if p.returncode:errors.append(log)
        if pending and len(active)<parallel:
            tag,args=pending.pop(0)
            log=OUT/'runlogs'/f'{time.time_ns()}-{tag}.log'
            with log.open('xb')as fp:
                p=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',*args],stdout=fp,stderr=-2)
            active[p]=log
            time.sleep(2.7)
        else:time.sleep(.8)
    if errors:
        print(errors[0].read_text('utf8',errors='replace')[-1000:])
        raise RuntimeError([p.name for p in errors])
    for arm in ('PT'if mode=='remaining'else'L'):
        a='paired'if arm!='L'else'separate'
        assert all((OUT/slot(a,arm,i)).exists()for i in range(512))
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
