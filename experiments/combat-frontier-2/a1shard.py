"""Same query list and same OP4 executable as LOCK-PRICE. Sort by decreasing
horizon so a fresh process need not precompute units beyond its first depth.
Close the memo when approaching memory limits. Restore the original output order."""
from a1price import *
import inspect
import a1price
def label(i,a):
    code=inspect.getsource(a1price.label)
    edits=[
        ('def label(', 'def guarded_label('),
        ('for num,((depth,st),idx)in enumerate(idmap.items()):','''for num,((depth,st),idx)in enumerate(sorted(idmap.items(),key=lambda q:(-q[0][0],q[0][1][0],q[1]))):'''),
        ('            assert num==idx','            assert idmap[depth,st]==idx'),
        ('books[num]=','books[idx]='),('words[num]=','words[idx]='),
        ('words=list(books.values())','words=[books[j]for j in range(len(books))]'),
        ('with closing(op.DP(version))as oracle:', 'with closing(Reader(version,i,a))as oracle:'),
        ('assert ram()>4e9 and peak(oracle.p)<5.5e9','assert ram()>4e9 and peak(oracle.p)<5.5e9,(ram(),peak(oracle.p),i,a,num)'),
        ('elapsed=time.perf_counter()-stamp,inputs=pids','elapsed=time.perf_counter()-stamp,shards=oracle.shards,inputs=pids')]
    for src,dst in edits:
        assert code.count(src)==1,src
        code=code.replace(src,dst)
    env=dict(globals())
    exec(code,env)
    env['guarded_label'](i,a)
class Reader:
    def __init__(self,tag,i,a):
        self.tag=tag;self.i=i;self.a=a
        self.impl=op.DP(tag);self.p=self.impl.p
        self.shards=[];self.reset=False;self.n=0
    def close(self):self.impl.close()
    def call(self,init,a,t,*args):
        if self.reset:
            self.impl.close()
            while ram()<7e9:
                ready(False);time.sleep(20)
            self.impl=op.DP(self.tag);self.p=self.impl.p;init=1;self.reset=False
        y=self.impl.call(init,a,t,*args)
        self.n+=1
        fresh=peak(self.p)
        stats=y[5]
        self.reset=fresh>4.22e9 or stats[9]>(7100000 if self.tag=='k8'else 3500000)
        if self.reset or self.n%250==0:
            print(self.i,self.a,self.n,t,fresh,ram(),stats[9:11],self.reset,flush=True)
        if self.reset:self.shards.append([self.n,t,fresh,stats[9:11]])
        return y
def runqueue(lane):
    # Use the same task order, available memory gates and cutoff.
    env=dict(vars(a1price),__file__=__file__)
    exec(inspect.getsource(a1price.run),env)
    env['run'](lane)
if __name__=='__main__':
    if sys.argv[1]=='label':label(*map(int,sys.argv[2:]))
    else:runqueue(int(sys.argv[1]))
