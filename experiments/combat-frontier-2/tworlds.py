"""Replay actual v30 on the paired controlled lab worlds, kept apart from graph prices."""
from applications import zones,decks,key
from tlink import *
dual_decks=[0,1,2,4,7,10,22]
worlds=[(i,a)for i in (7,8)for a in dual_decks]+[(i,a)for i in zones for a in decks]+[(0,a)for a in (1,7,10)]
def path(i,a):
    if i<5:return key(i,a)
    return t.LOG/f'combat-optimal-4/run01/gap/{(7,19)[i-7]}-{a:02}.gz'
def indices(i,a):
    data=orjson.loads(gzip.open(path(i,a)).read())
    if i<5:
        return [(x['master'],opt(i,a,x['master'])[1],x['root'])for x in data if x['arm']=='P']
    return [(x['s'],x['n'],x['k'])for x in data['rows']if x['arm']=='P']
def register():
    lock('PAIRED',dict(worlds=worlds,total=sum(len(indices(*j))for j in worlds),note='Collect actual TREE-10 mathematical-path native lab trajectories on all historical P worlds. Only admission and technical failure counts until multi-actor freeze, except the development cases. Compare sample R at reached public states separately from finite HP. For the main single group check original trajectories against the conditional public graphs. No online lookup.'),
         [*map(lambda j:path(*j),worlds),labexe(3),labexe(4)])
def cell(i,a,h,obs):
    start=time.perf_counter()
    file=W/f'realT-{i}-{a}.gz'
    if file.exists():
        assert read(file.with_suffix('.check'))['sha']==digest(file)
        return
    h.p=obs
    results=[]
    ok=0
    for s,n,k in indices(i,a):
        ready(False)
        assert opt(i,a,s)[1]==n
        ans=h.quote(dict(seed=n))
        ok+=int('error'not in ans and 'pass_to_native'not in ans)
        results.append(dict(master=s,n=n,root=k,t=ans))
    z=orjson.dumps(results,option=orjson.OPT_NON_STR_KEYS)
    with gzip.open(file,'xb',compresslevel=2)as f:f.write(z)
    assert orjson.loads(gzip.open(file).read())==orjson.loads(z)
    dump(file.with_suffix('.check'),dict(sha=digest(file),i=i,a=a,n=len(results),ok=ok,wall=time.perf_counter()-start))
    print(i,a,len(results),ok,round(time.perf_counter()-start,1),flush=True)
def run():
    verify()
    assert read(D/'PAIRED.json')['plan']['worlds']==list(map(list,worlds))
    with closing(ma.E58())as h,closing(Live(3))as p3,closing(Live(4))as p4:
        old=h.p
        for i,a in worlds:cell(i,a,h,p3 if i<5 else p4)
        h.p=old
if __name__=='__main__':globals()[sys.argv[1]]()
