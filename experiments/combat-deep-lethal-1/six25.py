"""Larger action/observation trees. Expand the support bitsets only in memory."""
from extension25 import *
import finite25 as T,space25 as Y,checkback25 as V
def unpack(tree):
    if 'sets'not in tree:return tree
    masks={}
    for ids,k in tree['sets']:
        assert len(set(ids))==len(ids)>0 and k not in masks
        masks[k]=sum(1<<i for i in ids)
    data=list(tree['data']);i=0
    def rec():
        nonlocal i
        data[i]=masks[data[i]];n=data[i+1];i+=2
        if not n:i+=1;return
        i+=4
        for _ in range(n-1):
            size=data[i+1];i+=2
            for _ in range(size):rec()
    rec();assert i==len(data)
    return dict(tree,data=data)
parser,planner=T.parse,U.value
T.parse=lambda a:parser(unpack(a))
U.value=lambda a:planner(unpack(a))
def expand(nm,bin,ids,k,draw,limit,n):
    L.go(nm,bin,ids,k,draw,int(limit),int(n))
    f=DL/nm;emit(f/'roster.json',dict(extra=fh(DL/'additional/roots.gz'),fixed=fh(f/'start.json'),catalog=fh(f/'catalog.json')))
def stage(nm,played):
    dst=T.D/nm;dst.mkdir(exist_ok=True)
    rows=Y.run_trials([played]);T.record(dst/'baseline.gz',rows)
    T.record(dst/'space.json',dict(audit=fh(Path(Y.__file__)),masks=fh(Path(__file__)),data=fh(dst/'baseline.gz'),summary=Y.summarize(rows),sources={played:fh(T.D/played/'done.json')}))
if __name__=='__main__':dict(expand=expand,census=T.census,play=F.cases,stage=stage,solve=U.do,check=V.audit)[sys.argv[1]](*sys.argv[2:])
