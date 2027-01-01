"""Optional structured observations, encoded before attaching any outcomes."""
from lab10 import *
from supply9 import estimate,Client,strata
import demand9
class Flow(Client):
    def __init__(self):
        self.trace={};self.hits=0
        super().__init__(H/'build/f8/flows.exe')
    def clear(self):
        self.trace.clear();self.memo.clear()
    def ask(self,s):
        self.calls+=1
        if s in self.memo:self.hits+=1;return self.memo[s]
        t=time.perf_counter_ns()
        self.proc.stdin.write(s.encode());self.proc.stdin.flush()
        row=self.proc.stdout.readline().split()
        if not row:raise RuntimeError(self.proc.stderr.read()[:500])
        assert row[0]==b'V'and len(row)==11
        due=None if row[2]==b'true'else float(row[1])
        x=(due,*map(int,row[3:]))
        if len(self.memo)>=4096:self.clear()
        if due!=None and '|116 'in s:
            f=self.proc.stdout.readline().split()
            assert f[0]==b'F'and len(f)==66
            a=list(map(float,f[1:]));assert abs(sum(a[:5])-due)<1e-7
            assert 0<=sum(a[18+15*i] for i in range(4))<=1.000001
            self.trace[hashlib.sha256(s.encode()).hexdigest()]=a
        assert self.proc.stdout.readline()==b'.\n'
        self.n+=1;self.ns+=time.perf_counter_ns()-t
        self.memo[s]=x
        return x
def compute(pipe,cols,ref=None):
    t=time.perf_counter_ns()
    pack=[]
    for col in cols:
        result=[]
        for y in col:
            if 'error'in y:r=dict(score=None,reason='cap')
            else:
                r=estimate(pipe,y,strata(16,4,2,4),'both',6000)
                if ref:
                    prev=estimate(ref,y,strata(16,4,2,4),'both',6000)
                    assert prev==r
                if r['score']!=None and 'wire'in r:r['series']=pipe.trace[r['wire']]
            result.append(r)
        pack.append(result)
    return pack,time.perf_counter_ns()-t
def roll(packs,ids):
    return {i:st.fmean(x[i]['score']for x in packs)for i in ids if all(x[i]['score']!=None for x in packs)}
def methods(u,pack):
    from join8 import combine
    ids=list(range(len(u['words'])));qs=roll(pack,ids);base=u['fast']
    vals=u['scores'];win=u['plan']
    eligible=[i for i,x in enumerate(vals) if x!=None]
    if len(eligible)>=2 and not u['special']:
        win=combine(vals,win,[{str(i):c[i]for i in eligible}for c in pack])[0]
    return dict(Plan=u['plan'],Fast=base,Joint=win,Direct=max(qs,key=lambda i:round(qs[i],7))if len(qs)==len(ids)else base)
if __name__=='__main__':
    from bridge_f10 import select
    tasks=[];t=time.perf_counter()
    with closing(Flow())as e,closing(Client(W9/'bin/q3.exe'))as f:
        work=Counter()
        for r in select('demo'):
            data=get(W/'scout'/(r['id']+'.gz'))['menus']
            e.clear();f.memo.clear()
            for k,u in enumerate(data):
                z,ns=compute(e,u['cols'],f)
                work['n']+=1;work['full']+=len(roll(z,range(len(u['words']))))==len(u['words'])
                work['req']+=sum(map(len,z));work['good']+=sum('series'in a for row in z for a in row)
                work['reveal']+=any(a in u['barriers']for a in u['words'])
                if k==0:
                    b=methods(u,z)
                    i=b['Plan'];l=next((j for j,w in enumerate(u['words'])if j!=i and w in u['barriers']),int(i==0))
                    tasks.append(dict(root=r['id']+'_0',case=r['id'],step=0,indices=[i,l],prefix=[],words=u['words'],columns=2,base=sig(u['q']['board']),input=sig([u,z])))
        print(work,round(e.ns/1e6),round(f.ns/1e6),e.n)
        log(W/'demo.json',dict(cost=work,ns=e.ns,ref=f.ns,cold=e.cold,unique=e.n,tasks=tasks))
