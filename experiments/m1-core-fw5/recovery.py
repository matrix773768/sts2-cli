"""Reload each optimizer; replay one already recorded on-policy batch per arm."""
from pilot import *
from zipfile import ZipFile
def main():
    evidence={}
    for arm in ('A','B'):
        out=HERE/arm
        for p in out.glob('*.pt'):
            model,opt,cp=init(p)
            assert cp['exe']==digest(ENGINE)
            random.Random().setstate(cp['random'])
            torch.Generator().set_state(cp['torch'])
            for param,st in opt.state.items():
                assert st['exp_avg'].shape==param.shape and st['exp_avg_sq'].shape==param.shape
                assert torch.isfinite(st['exp_avg']).all() and torch.isfinite(st['exp_avg_sq']).all()
        p=min(out.glob('decisions-*.pt'),key=lambda p:int(p.stem.split('-')[1]))
        model,opt,cp=init(p)
        st=cp['state']
        rng=random.Random();rng.setstate(cp['random'])
        runner=Runner(ENGINE,WORK/('restore-'+arm),3);model.export(runner.weights)
        count=10*max(1,min(8,round(4096/(10*st['avg']))))
        jobs=[]
        for i in range(count):
            n=st['attempts']+i
            task='A' if arm=='A' or n%10==0 else 'C'
            jobs.append(dict(job(86000000+n,rng.getrandbits(63),task),contract='repair'))
        rows,data=runner.collect(jobs,True)
        with ZipFile(out/'training.zip') as z:
            assert z.testzip() is None
            rec=json.loads(gzip.decompress(z.read(f"u{st['update']+1:05d}.gz")))
        assert st['total']+len(data)==rec['total']
        for t,h in rec['tasks'].items():
            actual=summarize([r for r in rows if r['task']==t])
            assert all(actual[k]==v for k,v in h.items())
        evidence[arm]=dict(milestone=p.name,next_update=rec['update'],admitted=len(data),attempts=count,matching_all_logged_task_statistics=True)
    write(HERE/'recovery.json',evidence)
if __name__=='__main__':main()
