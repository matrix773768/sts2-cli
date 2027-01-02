"""Single-pass gathering through DATA-2 public and label views, never through D."""
from intake13 import *
import functools,random,zlib
ZONES=['hand','top','bottom','bag','discard','exhaust','play']
class Views(library2.Dataset):
    # One physical read per selected fight, no export of the private tape.
    def battle(self,k,audit=False):
        if k!=getattr(self,'last',None):
            self.last=k
            self.row=super().battle(k,False)
        return self.row
class Pack:
    def __init__(self):self.rev={};self.objects=[]
    def encode(self,c):
        h=raw(c)
        if h not in self.rev:
            self.rev[h]=len(self.objects);self.objects.append(c)
        return self.rev[h]
    def board(self,b):
        assert set(b)==library2.FIELDS and b['phase']=='PlayerTurnStart' and not b['terminal']
        z=dict(b)
        for k in ZONES:
            z[k]=([[self.encode(x),n]for x,n in b[k]] if k=='bag'else [self.encode(x)for x in b[k]])
        return z
def batches(name):
    for file in sorted((W/'panels'/name).glob('*.gz')):
        x=read(file);cards=x['objects']
        for c,u,k,i,b,y in x['rows']:
            for t in ZONES:b[t]=([[cards[j],n]for j,n in b[t]]if t=='bag'else[cards[j]for j in b[t]])
            yield c,u,k,i,b,y
def make(arg):
    path,sub,paths=arg
    if path.exists():
        assert read(path)['identity']==sig(sub)
    else:
        db=Views(only=paths);p=Pack();rows=[]
        ask=[(k,i)for c,u,k,i in sub]
        for (c,u,k,i),x,y in zip(sub,db.batch(ask,'public'),db.batch(ask,'label'),strict=True):
            b=x['board']
            assert y['h']==b['hp'] and y['y']==b['hp']-y['hp_T']
            rows.append([c,u,k,i,p.board(b),y['y']])
        guard(30000000);save(path,dict(objects=p.objects,rows=rows,identity=sig(sub)))
    return path.name,digest(path),path.stat().st_size
def build(tag,g,n):
    if g=='report':assert stage('models')['report']==str(n)
    folder=W/'panels'/tag
    a=guard(260000000);begin=time.perf_counter()
    db=Views();assert db.plan==PLAN
    tbl=index(db)
    assert all(len(tbl[g,c])==stage('start')['members'][g+c] for c in CELLS)
    ids=list(select(tbl,g,n));assert len(ids)==len({(k,i)for c,u,k,i in ids})==4*n
    ids.sort(key=lambda v:(db.bykey[v[2]][0].name,db.bykey[v[2]][1][1],v[3]))
    assert all(group(u)==g for c,u,k,i in ids)
    print('selected',tag,len(ids),len(set(r[1]for r in ids)),round(time.perf_counter()-begin,2),flush=True)
    att=sig(ids)
    put(W/'panels'/(tag+'.sha'),att.encode())
    ticks=Counter();owners=set();parts=[];shards=set()
    from concurrent.futures import ProcessPoolExecutor
    args=[]
    for j in range(0,len(ids),3072):
        sub=ids[j:j+3072]
        paths=sorted({db.bykey[k][0] for c,u,k,i in sub})
        args.append((folder/f'{j:07}.gz',sub,paths))
        for c,u,k,i in sub:
            owners.add(u);shards.add(db.bykey[k][0]);ticks[c]+=1
    with ProcessPoolExecutor(min(6,len(args)))as pool:
        for j,result in enumerate(pool.map(make,args)):
            parts.append(result)
            if j%8==0:print(tag,j+1,round(time.perf_counter()-begin,2),private_bytes(),flush=True)
    elapsed=time.perf_counter()-begin
    print(tag,ticks,len(owners),elapsed,sum(r[-1]for r in parts),len(shards),flush=True)
    freeze('data_'+tag,partition=g,from_start=digest(W/'start.json'),selection=att,pieces=parts,rows=ticks,
           ancestors=len(owners),shards=len(shards),seconds=elapsed,initial=a,code=code('cache13.py','intake13.py'))
def pilot():build('pilot','train',768)
def main():
    cfg=stage('design')
    for t in ['train','tune']:
        if not (W/('data_'+t+'.json')).exists():build(t,t,cfg[t])
def report():build('report','report',stage('design')['report'])
def checkset(name):
    x=stage('data_'+name)
    for n,h,b in x['pieces']:assert digest(W/'panels'/name/n)==h
    return x
