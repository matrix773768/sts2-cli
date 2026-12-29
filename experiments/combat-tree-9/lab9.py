from build9 import *
from roots9 import sample
class Tree:
    def __init__(self,tag):
        self.tag=tag
        self.exe=binary(tag)
        self.log=OUT/'stderr'/f'{time.time_ns()}.log'
        self.log.parent.mkdir(exist_ok=True)
        env=dict(os.environ,TREE9_MODEL=str(network()),RUST_BACKTRACE='1')
        with self.log.open('xb') as fp:
            self.p=subprocess.Popen([self.exe],stdin=-1,stdout=-1,stderr=fp,env=env)
    def ask(self,**q):
        guard()
        self.p.stdin.write(orjson.dumps(q)+b'\n');self.p.stdin.flush()
        x=self.p.stdout.readline()
        if not x:
            raise RuntimeError(self.log.name+'\n'+self.log.read_text('utf8',errors='replace')[-1800:])
        return orjson.loads(x)
    def close(self):
        self.p.stdin.close();self.p.wait()
def stats(x):
    if 'gap' in x:return dict(gap=x['gap'])
    steps=[r['s'] for r in x['rows'] if r['s']]
    count=Counter()
    for s in steps:count.update({k:v for k,v in s['work'].items() if type(v)==int})
    return dict(won=x['won'],hp=x['hp'],paid=x['paid'],n=len(steps),recursive=sum(s['free']>0 for s in steps),
        deep=sum(s['back']>0 for s in steps),d1=round(mean(s['mass'][0][0] for s in steps),6),m=count['m'],g=count['g'],checks=count['checks'],ms=round(x['wall']/1e6,1))
def pilot(tag,name,n,fuel=58000,check=1):
    rows=get('dev/survey.json')['rows']
    rows=sorted((r for r in rows if r['j']<n),key=lambda r:r['j'])
    with closing(Tree(tag)) as h:
        for r in rows:
            case=f"{r['cell']}-{r['j']}"
            k=f'dev/{name}/{case}.gz'
            if (OUT/k).exists():continue
            q=sample(r['pos'])
            try:
                x=h.ask(**q,inspect=bool(check),trace=check==2,fuel=fuel)
                info(case,r['enc'],stats(x))
                save(k,orjson.dumps(x))
            except Exception:
                save(f'incidents/{time.time_ns()}.json',dict(case=case,error=traceback.format_exc(),tag=tag))
                raise
if __name__=='__main__':pilot(*sys.argv[1:3],*map(int,sys.argv[3:]))
