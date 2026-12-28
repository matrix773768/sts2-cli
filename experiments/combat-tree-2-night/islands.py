"""After-action controls on selected already opened hard developer roots.
Run four treatments (first commitment x continuation) on identical new execution
conditions per case. All future choices rebuilt from public positions.
"""
from outpost import *
import random
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
LOCS={'Eel':('skill55c','56_3','v55c',0,'Leaf'),
      'Steam':('rapids3','57_7','w6',10,'Rotate'),
      'Offer':('hello4','53_6','h2',0,'Rotate'),
      'Clock':('jade2','51_7','w5',5,'Leaf'),
      'Bomb':('south','48_7','v55c',4,'Rotate'),
      'Fell':('south','59_7','v55c',0,'Leaf')}
def case(key):
    src,k,tag,index,b=LOCS[key]
    ctx={a:get(f'{src}/{k}-{a}.gz')for a in ('Press',b)}
    v=ctx['Press'];s=tuple(v['steps'][index]['s'])
    assert all(tuple(q['steps'][index]['s'])==s and q['initial']==v['initial']for q in ctx.values())
    posts={a:next(c for c in q['calls']if c['index']==index)for a,q in ctx.items()}
    return v['initial'],s,posts,{a:Setup(**v['cfg'])for a,v in ctx.items()}
@contextmanager
def external(tag,dst='lot'):
    exe=OUT/dst/tag/'check.exe'
    assert get(exe.parent/'build.json')['exe']==pin(exe)
    with subprocess.Popen([exe],stdin=-1,stdout=-1,text=True,bufsize=1)as p:
        def io(*a):
            p.stdin.write(' '.join(map(str,a))+'\n')
            p.stdin.flush();v=p.stdout.readline()
            if not v:raise RuntimeError((tag,'executor'))
            return list(map(int,v.split()))
        try:yield io
        finally:
            p.stdin.close()
            assert not p.wait()
def pick(q):
    d=q['d']
    return list(d['word'].to_bytes(d['length'],'little'))
def compare():
    for key,(src,k,tag,i,ref) in LOCS.items():
        guard()
        init,s,posts,arm=case(key);n=0
        with external(tag)as io,service(tag)as h:
            for a,cfg in arm.items():
                v=get(f'{src}/{k}-{a}.gz')
                y=quote2(h,init,cfg,0,s)
                assert y['F']==posts[a]['offers']and decode(y)['j']==posts[a]['d']['j']
                for j,row in enumerate(v['steps'][:-1]):
                    z=v['steps'][j+1]['s']
                    den,fee,d,t,size=io(*init['code'],*row['s'],row['a'])
                    num,=io('member',*z)
                    assert num>0 and num*row['den']==den*row['num'] and row['paid']==fee,(key,j,a,num,den,row['num'],row['den'],fee,row['paid'])
                    n+=1
        print(key,n)
def config(dst='isle',n='48',keys=','.join(LOCS),begin='0'):
    calls={};settings={}
    for key in keys.split(','):
        init,s,posts,arm=case(key)
        k=LOCS[key][1];tag=LOCS[key][2]
        calls[key]=dict(start=sha(raw([init,s])),arms={a:asdict(c)for a,c in arm.items()},tag=tag,
                        exe=pin(executable(tag)),external=pin(OUT/'lot'/tag/'check.exe'),first={a:pick(q)for a,q in posts.items()})
        assert len({tuple(p)for p in calls[key]['first'].values()})==2
        settings[key]=[number('post-open-2-island',key,j)for j in range(int(begin),int(begin)+int(n))]
    spec=dict(code=pin(HOME/'islands.py'),cases=calls,n=int(n),settings=settings,
        role='Selected post South-repair developer contrasts only. Conditional at same public decision. Same first comparison and both continuations. Not timing, not validation.',
        metric='alive and joint survival paid. Report individual losses separately and also paid+128 mortality. No replacement. Censor on error/cap 96.',
        random='Python randrange on announced integer mass, after issuing path. One random draw per nondeterministic reveal. Reset per combination.')
    keep(dst+'/spec.json',spec)
    return spec
def query(h,init,s,cfg):
    v=quote2(h,init,cfg,0,s);d=decode(v)
    assert d['length']and not d['sampled']
    return dict(path=pick(dict(d=d)),price=d['quote'],j=d['j'],m=d['m'],state=d['state'],offers=sha(raw(v['F'])),fee=d['fee'])
def episode(io,init,s,ref,remainder,seed,choose):
    rnd=random.Random(seed);steps=[];paid=0
    for j in range(96):
        a=ref if not j else remainder
        d=choose(s,a)
        den,fee,n,t,size=io(*init['code'],*s,*d['path'])
        assert den>0
        rank=rnd.randrange(den) if den>1 else 0
        prob,win,*nexts=io('ticket',rank)
        assert 0<prob<=den and len(nexts)==387 and not nexts[138]
        dead=not nexts[123]
        bill=fee-128*int(dead)
        assert 0<=bill<=s[123] and not (win and dead)
        paid+=bill
        steps.append(dict(**d,den=den,rank=rank,num=prob,bill=bill,w=win,turn=t,draw=n,rows=size,after=sha(raw(nexts))))
        s=tuple(nexts)
        if dead or win:return dict(lead=ref,rest=remainder,paid=paid,win=win,score=paid+128*int(dead),steps=steps)
    raise RuntimeError('unfinished')
def worker(dst,key,indices):
    spec=get(dst+'/spec.json');tag=spec['cases'][key]['tag']
    init,s,posts,arm=case(key)
    memo={}
    with external(tag)as io,service(tag)as h:
        def choose(y,a):
            if (y,a)not in memo:memo[y,a]=query(h,init,y,arm[a])
            return memo[y,a]
        for a in arm:
            q=choose(s,a)
            assert q['path']==pick(posts[a]) and q['offers']==sha(raw(posts[a]['offers']))
        for i in indices:
            path=OUT/dst/key/(str(i)+'.gz')
            if path.exists():continue
            guard();seed=spec['settings'][key][i];out=[]
            for a in arm:
                for b in arm:out.append(episode(io,init,s,a,b,seed,choose))
            save(path,dict(index=i,seed=seed,ys=out))
            if i%8==0:print(key,i,[(v['win'],v['paid'])for v in out],flush=True)
    return len(memo)
def run(dst='isle',threads='5',parts='3',serial=''):
    spec=get(dst+'/spec.json');assert spec['code']==pin(HOME/'islands.py')
    cases=serial.split(',')if serial else spec['cases']
    work=[(dst,k,range(j,spec['n'],int(parts)))for j in range(int(parts))for k in cases]
    with ThreadPoolExecutor(int(threads))as tp:
        print(sum(tp.map(lambda item:worker(*item),work)))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
