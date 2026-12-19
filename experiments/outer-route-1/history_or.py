"""CD1 fresh/train only. Bind to the OE0 authenticated reduction, never its experimental predictions."""
from base_or import *
import subprocess,concurrent.futures
E=U.parents[1]/'outer-explore-0/main'
def select():
    assert digest(E/'inventory.json.gz')==load(E/'closed.json')['index']['sha256']
    assert digest(E/'register.json.gz')==load(E/'inventory.json.gz')['register.json.gz'][1]
    r=load(E/'register.json.gz')
    for k in ('plan','catalog'):assert digest(A/r[k]['path'])==r[k]['sha256']
    assert r['counts']['train_full']==57595
    chosen={}
    for ref in r['groups']:
        p=A/ref['path']
        assert digest(p)==ref['sha256']
        for item in load(p)['rows']:
            if item['status'] not in ('Death','Boss2Clear'):continue
            n=item['seed']
            assert n not in chosen
            chosen[n]=(ref,item)
    assert len(chosen)==57595
    ids=sorted(chosen,key=lambda s:sig(['OR1-hist',s]))[:3072]
    assert set(ids).isdisjoint(x['seed'] for x in load(U/'reservation.json')['reserved'])
    return [chosen[n] for n in ids]
def collect(task):
    part,group=task
    binary=load(U/'observer.json')
    path=A/binary['path']
    assert digest(path)==binary['sha256']
    out=[]
    with subprocess.Popen([path],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          creationflags=subprocess.CREATE_NO_WINDOW) as p:
        try:
            for i,(ref,row) in enumerate(group):
                if i%32==0:guard()
                p.stdin.write(orjson.dumps(dict(seed=row['seed'],tape=row['tape'],map=i==0))+b'\n')
                p.stdin.flush()
                x=orjson.loads(p.stdout.readline())
                assert x and x['fp']==row['fp'] and x['death']==(row['status']=='Death')
                assert all(x['end'][k]==v for k,v in row['end'].items())
                assert [[f['i'],f['room']] for f in x['fights'] if f['act']==2]==[r[:2] for r in row['room']]
                assert len(set(f['i'] for f in x['fights']))==len(x['fights'])
                assert all('post' in f for f in x['fights'])
                x.pop('end')
                x.update(seed=row['seed'],status=row['status'],ref=ref['sha256'])
                out.append(x)
                if (i+1)%256==0:print(part,i+1,round(elapsed(),1),flush=True)
        finally:
            p.stdin.close()
            assert p.wait(timeout=15)==0
    dest=U/'history'/f'{part}.gz'
    save(dest,out)
    return dict(n=len(group),battles=sum(len(t['fights']) for t in out),file=dest.name,sha=digest(dest))
if __name__=='__main__':
    guard()
    with lock('history'):
        chosen=select()
        print('selected',len(chosen),round(elapsed()),flush=True)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            parts=list(pool.map(collect,[(j,chosen[j::4]) for j in range(4)]))
        put(U/'history.json',dict(input=digest(E/'register.json.gz'),parts=parts,
            sources={p['sha256']:p for p,r in chosen},rows=[r['seed'] for p,r in chosen],
            policy='CD1 fresh/train Legacy-A2 P0 FULL',closed=digest(E/'closed.json')))
        print(parts,elapsed())
