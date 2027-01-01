"""Repeatable checks on existing evidence. No changes to any experiment.
The initial pass inside the window also retains the reports and first seals."""
import hashlib,json,subprocess,sys,time,os
from clock7 import H,W,D,X,ROOT,pulse,state
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get(p):return json.loads(p.read_bytes())
def record(p,obj):
    with p.open('xb')as f:f.write(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()+b'\n')
def run(capture=False):
    assert __debug__ and not os.getenv('F7_SPACE')
    if capture:
        assert not (H/'closed.json').exists()and not (D/'REVIEWED.json').exists()
        pulse('reviewBegin',True)
    specs=['archive7.py inputs','archive7.py lint','attest7.py all','custody7.py','recount7.py','witness7.py',
           'readback7.py check readPlanFinal','trace7.py w1252Boss Plan,T 24 10','trace7.py w0111Boss C,N,Fast,Plan,Uniform,Gap 4 3']
    results=[]
    for k,line in enumerate(specs):
        start=time.monotonic()
        command=[sys.executable,'-X','utf8','-B',*line.split()]
        job=subprocess.run(command,cwd=X,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=dict(os.environ,
             OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1'))
        result=dict(argv=command,status=job.returncode,seconds=round(time.monotonic()-start,4),out=job.stdout.decode('utf-8'))
        if capture:
            if job.returncode:record(H/'failures'/('examination'+str(time.time_ns())+'.json'),result)
            pulse('reviewStep'+str(k))
        results.append(result)
        print(line,result['seconds'],result['out'][:65].strip(),flush=True)
        if job.returncode:
            print(result['out'][-600:])
            job.check_returncode()
    for name in ['CUSTODY','RECOUNT']:
        assert get(H/('initial_'+name+'.json'))==get(D/(name+'.json'))
    for key in ('readPlanFinal','shadowOne','shadowTwo'):
        j=get(H/'jobs'/(key+'.json'))
        assert not j['identity']['denied']and j['n']==157 and j['roots']==1234
    if capture:
        target=H/'jobs/quality.json'
        record(target,results)
        paths=[target]+sorted(X.glob('*.py'))+sorted(X.glob('*.rs'))+sorted(D.glob('*.csv'))+sorted(D.glob('*.json'))
        final=pulse('reviewComplete')
        ticks=[get(p)for p in (H/'clock').glob('*.json')]
        assert all(v['ac']==1 and v['free']>72000000000 and v['left']>0 for v in ticks)
        record(D/'REVIEWED.json',dict(role='Retrospective integrity record. FROZEN remains the sole acceptance plan.',
            at=final,checks=[r['argv'][4:]for r in results],files={f.relative_to(ROOT).as_posix():hashfile(f)for f in paths},
            clockSamples=len(ticks),minFree=min(v['free']for v in ticks)))
    else:
        for k,h in get(D/'REVIEWED.json')['files'].items():assert hashfile(ROOT/k)==h,k
if __name__=='__main__':run('record'in sys.argv)
