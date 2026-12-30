"""Request broker. Commit the chosen queries and answers before a scoring process."""
from envss import *
import os,sys
from contextlib import contextmanager
@contextmanager
def remote(name='predictss.py'):
    args=[sys.executable,'-B','-I','-u',str(HOME/name)]
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with subprocess.Popen(args,env=env,stdin=-1,stdout=-1)as p:
        def ask(data,read_answer=True):
            p.stdin.write(orjson.dumps(data)+b'\n');p.stdin.flush()
            if read_answer:
                line=p.stdout.readline()
                assert line, 'child did not reply'
                return orjson.loads(line)
        try:yield ask
        finally:
            if p.poll() is None:
                ask(None,False);p.stdin.close()
            assert p.wait()==0

def redact(a):
    return [[l,h,b['base'],b['via'],b.get('pub'),b.get('menu'),b.get('first')]for l,h,_,_,b in a['rows']]
def collect(series,version,options=None):
    guard()
    files=sorted((OUT/'grid'/series).glob('*.gz'))
    assert files
    book={};complete=Counter()
    if options is None:options=[[s,k]for s in ['uniform','value','design']for k in [1,2,4,8,16]]
    path=OUT/'guess'/version
    assert not (path/'commit.json').exists()
    with remote()as ask:
        for f in files:
            obs=read(f)
            if obs['group']=='held':assert (OUT/'freeze.json').exists()
            arms=obs['data']['arms']
            if len(arms)!=2:continue
            views=list(map(redact,arms))
            predictions=[]
            for s,k in options:
                ids=ask(dict(arms=views,k=k,select=s))
                assert len(ids)==2
                y=[]
                for a,I in zip(arms,ids):
                    assert len(set(I))==len(I)<=k and all(0<=i<len(a['rows']) for i in I)
                    cells=[a['rows'][i][-1]for i in I]
                    assert not any(t['end']for t in cells)
                    y.append([t['deep']-t['base'] for t in cells])
                out=ask(y)
                predictions.append([s,k,ids,y,out])
            key=f.stem
            obj=dict(version=version,key=key,hash=digest(f),pred=predictions,view=sha(orjson.dumps(views)))
            result=path/f.name
            write(result,orjson.dumps(obj))
            book[key]=digest(result)
            complete['full'if all(a['full']for a in arms)else'quadrature']+=1
    info(version,len(files),complete,save('guess/'+version+'/commit.json',dict(at=now(),series=series,
        worker=digest(HOME/'predictss.py'),broker=digest(__file__),files=book,options=options)))
if __name__=='__main__':collect(*sys.argv[1:])
