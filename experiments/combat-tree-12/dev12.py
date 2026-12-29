"""TREE-8 development panel only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact12 import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
class Trial(Compact):
    def decide(self,g,s,index):
        if self.proc is None or self.proc.poll() is not None:
            self.proc=subprocess.Popen([self.path,ft.G1],stdin=-1,stdout=-1,bufsize=1,text=True)
        t=time.perf_counter_ns()
        v=ft.quote2(self.proc,dict(code=g.code,state=g.init),ft.limb(58),0,s,shift=index)
        d=ft.decode(v)
        return dict(d,path=ft.physical.path(d),ns=time.perf_counter_ns()-t,paid=d['fee'],ix=d['j'],
                    report={k:v[k]for k in ('F','L','M','J2','V','U12','R12')if k in v})
def work(jobs,label,exe):
    with closing(Trial())as lab:
        lab.path=exe
        for cell,j,pair in jobs:
            key=f'dev/{label}/{cell}-{j}.gz'
            if (OUT/key).exists():continue
            guard()
            req,_=oldmath.sample('dev',*pair)
            r=lab.play(req)
            if r.get('failed'):info(cell,j,r['failed'],r['foe'])
            save(key,orjson.dumps(r))
    return len(jobs)
def dev(label,bin,which,n):
    verify();dev=api.cohort('dev',192)
    pool=get('dev/scan192.gz' if which!='fix' else 'dev/scan193.gz')
    assert label.isidentifier() and 1<=n<=5
    jobs=[(c,j,dev[c][j])for c,j,e,z,o,t,h in pool if (not z and
        (which=='boss'and c=='1Boss' or which=='added'and o or which=='all' or
         which=='fix'and not (OUT/f'dev/clean1/{c}-{j}.gz').exists() or
         which=='smoke'and j in(0,1,40,90,164) or which=='elite'and c=='1Elite'))]
    exe=(bundle()if bin=='base'else OUT/bin)/'tree.exe'
    save(f'dev/{label}-setup.json',dict(digest=digest(exe),scope=which,n=len(jobs),code=digest(HOME/'compact12.py')))
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as p:
        fs=[p.submit(work,jobs[i::n],label,exe)for i in range(n)]
        info('development',label,sum(f.result()for f in fs))
if __name__=='__main__':dev(*sys.argv[1:4],int(sys.argv[4]))
