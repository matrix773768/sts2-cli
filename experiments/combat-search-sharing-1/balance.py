"""Scheduling only. Assign complete disjoint residue classes to three workers.
First-block timings never change which roots or which columns are scored."""
from lockss import *
def schedule(version,first,n,block,parts):
    v=locked();first,n,block,parts=map(int,(first,n,block,parts))
    plan=OUT/'cont'/version
    p=read(plan/'plan.json');rows=p['rows']
    assert version in ('hc','rc') and first>=4 and n>0 and first+n<=128
    assert (version!='hc' or p['compare']==v['compare'])and 3<=parts<=36
    bins=[0.]*parts;paired=[]
    for i,e in enumerate(rows):
        key=e['r']['key'];q=read(plan/'full'/(key+'-00000.gz'))
        assert q['key']==key and q['offset']==0 and q['n']==4
        z=sum(t[7] for y in q['record']['runs']for t in y)*1.e-9
        bins[i%parts]+=z
        paired.append(z)
    jobs=sorted(range(parts),key=lambda i:-bins[i])
    meta=dict(version=version,plan=digest(plan/'plan.json'),begin=first,n=n,block=block,lanes=3,
              parts=parts,expenses=bins,sequence=jobs[:],time=now())
    save(f'schedule/{version}-{first}-{time.time_ns()}.json',meta)
    active={};cum=0.
    while active or jobs:
        while jobs and len(active)<3:
            lane=jobs.pop(0)
            args=['part','judge1',version,0,first,n,block,0,lane,parts]
            active[lane]=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',str(HOME/'strongss.py'),*map(str,args)])
        for k,w in list(active.items()):
            if w.poll()is not None:
                assert w.returncode==0,k
                del active[k];cum+=bins[k]
                info(now(),'done slot',k,round(cum/sum(bins),4))
        if active:time.sleep(.8)
    info('joined',version,len(rows),first,first+n)
if __name__=='__main__':schedule(*sys.argv[1:])
