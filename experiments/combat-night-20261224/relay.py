"""Bound aggregate worker lifetime between whole donor groups.
Use the original producer, immutable jobs, same number of workers and same concurrent.futures API.
Drain in-flight donors before swapping pools; latency includes every drain and subsequent warmup.
"""
from nbase import *
from concurrent.futures import ProcessPoolExecutor
import nightfixed as fix,compactfixed,diag
import multiprocessing as mp
class Pools:
    def __init__(self,k,initializer,initargs):
        path,slots,mask=initargs
        self.path=path;self.mask=mask;self.k=k
        self.pool=ProcessPoolExecutor(k,initializer=initializer,initargs=initargs)
        self.submitted=0;self.start=clock();self.members=[];self.old=0
    def __enter__(self):return self
    def __exit__(self,*a):
        self.pool.shutdown(wait=True)
        self.journal('finish')
    def journal(self,reason):
        d=guard()
        if not self.members:return
        log=dict(time=now(),previous=self.old,reason=reason,ram=d['ram'],free=d['free'],groups=self.members,arms=self.submitted,
                 elapsed=clock()-self.start,control=fh(Path(__file__)),workers=self.k)
        put(self.path/'cohorts'/f'{time.time_ns()}.gz',log)
        print('DRAIN',now(),reason,len(self.members),self.submitted,round(d['ram']/1e9,2),flush=True)
    def cycle(self,reason):
        self.pool.shutdown(wait=True)
        self.journal(reason)
        self.members=[];self.submitted=0;self.start=clock();self.old+=1
        self.pool=ProcessPoolExecutor(self.k,initializer=diag.restart,initargs=(self.path,mp.Value('i',0),self.mask))
    def submit(self,func,job=None):
        if func is fix.handshake:return self.pool.submit(func)
        assert func is compactfixed.generate
        m,src,group=job;cost=sum(len(arms)for _,arms in group)
        if self.submitted>=17000:self.cycle('scheduled')
        elif self.submitted>1600 and len(self.members)%8==0 and guard()['ram']<7.55e9:self.cycle('memory')
        self.submitted+=cost;self.members.append([m,cost])
        return self.pool.submit(func,job)
def check(path,prove=False):
    cfg=read(path/'spec.json');total=Counter();groups=set();res=[]
    for file in sorted((path/'cohorts').glob('*.gz')):
        q=read(file);assert q['workers']==cfg['workers']
        assert q['arms']==sum(c for m,c in q['groups'])
        for m,c in q['groups']:
            assert m not in groups
            groups.add(m)
            if prove:assert fix.group_path(path,m).is_file()
        total['arms']+=q['arms'];total['windows']+=1
        res.append([file.name,fh(file),q['reason'],q['arms'],q['elapsed']])
    assert total['arms']==sum(cfg['miss'].values())
    if prove:
        done=read(path/'done.gz');assert set(done['groups'])==groups
        assert total['arms']+cfg['cached']==cfg['count']*len(cfg['arms'])
        put(path/'drains.json',dict(total=total,logs=res,completion=fh(path/'done.gz')))
    print(path.name,total,len(groups))
def run(*args):
    fix.ProcessPoolExecutor=Pools
    compactfixed.run(*args)
    path=fix.BP/args[0]
    if (path/'done.gz').exists():check(path,True)
if __name__=='__main__':check(fix.BP/sys.argv[1])
