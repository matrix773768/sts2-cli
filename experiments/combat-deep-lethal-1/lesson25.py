"""Development-only public-information fixtures. No specialty or migration row is loaded."""
from context25 import *
from collections import Counter
from roster25 import gather
def courses():
    assert not (DL/'lock.json').exists()
    rs=read(DL/'devscan/roots.gz')
    assert fh(DL/'devscan/roots.gz')==read(DL/'devscan/roster-audit.json')['roots']
    return rs
def count(s):return sum(n for c,n in s['pub']['board']['bag'])
def eligible(roots,k=0):
    return [i for i,s in enumerate(roots)if count(s)>=5+int(k>0) and not any(s['pub']['board'][v]for v in ('top','bottom','potions'))]
def lesson(s,k,drawid,world=0,pot=False):
    n=count(s);m=n if k==0 else 6-k
    key=int(sig(['lethal/lesson/pile',s['row']['entry_key'],drawid])[:15],16)
    return dict(at=len(s['force']),deck=key,top=m,k=k,world=world,pot=pot)
def query(b,s,custom,arm='P',line=()):
    cfg=eng.P if arm=='P' else width()
    cfg=dict(cfg,nshare=True,nticks=True,lesson=custom,tx_force=s['force']+list(line))
    z=cut(b,cfg);v=head(z);assert z['world']['por']['counts'][0]==0
    return v
def public_check(pub,source,q):
    assert pub['step']==source['step']and pub['legal']==source['legal']and pub['masked']==source['masked']==None
    def piles(b):
        contents=Counter(sig(c)for c in b['top']+b['bottom'])
        for c,n in b['bag']:contents[sig(c)]+=n
        return contents
    s=source['board'];b=pub['board']
    assert all(b[k]==v for k,v in s.items()if k not in ('bag','top','bottom'))
    assert piles(s)==piles(b)
    assert len(b['top'])==q['top']and sum(n for c,n in b['bag'])==q['k']
def single(b,s,c,limit):
    left=query(b,s,dict(c,oracle=True,limit=limit))
    tree=left.pop('enumeration')
    pub=left['submission']['public']
    public_check(pub,s['pub'],c)
    wide=query(b,s,c,'W')
    assert wide['submission']['public']==pub
    return dict(case=c,limit=limit,root=sig(s),P=left,W=wide,tree=tree)
def init(folder,slots):
    global data,base,proto
    base=folder;proto=read(folder/'start.json');data=courses()
    boot(folder,slots)
def do(job):
    m,x,rows=job;source=xp.getdata(x);records=[]
    for t,r in rows:
        i,drawid=proto['ids'][t];s=data[i];assert s['row']==r
        b=bound(r,source,x)
        for k in proto['support']:
            if k and count(s)<6:continue
            c=lesson(s,k,drawid,pot=proto['pot']);name=f'{i}-{drawid}-{k}.gz';f=base/'trees'/name
            ensure(7e9)
            if f.exists():
                a=read(f);assert a['case']==c and a['root']==sig(s) and a['limit']==proto['limit']
            else:
                a=single(b,s,c,proto['limit']);emit(f,a,3)
            z=a['tree']
            records.append(dict(t=t,i=i,deck=drawid,k=k,path=name,sha=fh(f),steps=z['steps'],unresolved=z['fail']))
    return publish(base,job,records)
def go(tag,build,indices,ks,draws,limit,workers,pot='0'):
    data=courses()
    ids=eligible(data)if indices=='all'else [int(x)for x in indices.split(',')]
    plan=[[i,int(dd)]for i in ids for dd in draws.split(',')]
    cfg=dict(scope='devscan only; controlled legal conditional orders',ids=plan,support=list(map(int,ks.split(','))),limit=int(limit),pot=bool(int(pot)),
      roots=fh(DL/'devscan/roots.gz'),code=fh(Path(__file__)),guard='unknown artifacts not wins or losses')
    folder=spec(tag,build,cfg)
    launch(folder,do,jobs_for([data[i]['row']for i,j in plan]),int(workers),init,reserve=7e9)
    meta=[z for h in read(folder/'done.json')['files']for z in read(folder/'parts'/(h+'.gz'))['rows']]
    emit(folder/'catalog.json',meta)
    print(tag,len(meta),sum(q['steps']for q in meta),'complete',sum(not any(q['unresolved'])for q in meta))
    if len(meta)<20:print([(v['i'],v['k'],v['steps'],v['unresolved'])for v in meta])
if __name__=='__main__':go(*sys.argv[1:])
