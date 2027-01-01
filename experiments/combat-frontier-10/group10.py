"""Resident jobs with distinct outputs. No mutation of historical data or worker inputs."""
from lab10 import *
def run(name,jobs):
    verify('DESIGN');now=tick(name,True)
    assert 1<=len(jobs)<=6
    procs=[];notes=[]
    with ExitStack()as ctx:
        for i,task in enumerate(jobs):
            guard(False)
            path=H/'batch'/f'{name}-{time.time_ns()}-{i}.txt'
            path.parent.mkdir(exist_ok=True)
            stream=ctx.enter_context(path.open('xb'))
            p=subprocess.Popen([sys.executable,'-B','-u',*task.split(',')],cwd=E,stdout=stream,stderr=-2)
            procs.append(p);notes.append(dict(log=path.name,cmd=task,pid=p.pid))
            print(notes[-1],flush=True);time.sleep(1)
        while any(p.poll()==None for p in procs):
            time.sleep(8)
            # Each job also checks before each unit. Do not kill an in-flight transaction.
        for t,p in zip(notes,procs):
            t['code']=p.wait();print(t)
            if p.returncode:print((H/'batch'/t['log']).read_text()[-1150:])
    log(H/'batch'/f'{name}-{time.time_ns()}.json',dict(start=now,end=tick(name),jobs=notes))
    assert not any(t['code']for t in notes)
if __name__=='__main__':
    from contextlib import ExitStack
    run(sys.argv[1],sys.argv[2:])
