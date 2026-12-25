"""Read-only reproduction against the immutable experiment, with an optional first closure."""
from reader import proof,negative,mini
from replay1 import Buffered,replay,opening,counts
from bridge import Solver
from bounds import *
from itertools import groupby
from metrics import *
import gc,io
OUT=K/'results'
def rows(name):
    with (D/(name+'.csv')).open('r',encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def run():
    lock=read(K/'lock.json');o=read(K/'open.json')
    assert hashfile(K/'lock.json')==hashfile(D/'LOCK.json')
    for code,h in lock['runtime']['overlay'].items():assert hashfile(X/code)==h
    for a,h in o['weights'].items():assert hashfile(A/a)==h
    for k,y in o['rules'].items():assert source(CORE/k/'src')==y
    assert source(K2/'build/h2/source')==o['engine']
    for f,x in lock['runtime']['binary_and_weights'].items():
        if f=='weights':continue
        assert hashfile(K/f'build/{f}/dp.exe'if type(x)==str else A/x['path'])==(x if type(x)==str else x['sha256'])
    assert source(K/'design')==lock['pilot']['opening_manifest']
    seeds={};roster={}
    for name,n in [('paired',974),('native',725),('opening',38),('speed',28)]:
        src=read(K/f'design/{name}.json');assert len(src)==n
        for s,k,h,z in src:
            assert s not in seeds;seeds[s]=(k,h,z)
            if name=='paired':roster[s]=(k,h)
    assert len({s[1]for s in read(K/'design/native.json')})==725
    v=mini();assert negative()==5
    st=tick();vals=[]
    p=Solver()
    for t in (1,2):
        a=p(1,t,state(0,(6,)))
        assert a[:2]==['0','inf'if t==1 else '0']
        assert p(0,t,state(0,(6,)),(4,0,1,1,0),(1,4,0,0,0))[0]=='0'
    p.close()
    for i in range(7):
        z=proof(i);old=read(OUT/f'reader/{i}.json')
        for k in ('proof','value','lowEdges','graph','actions','obs','lowCache'):assert z[k]==old[k],(k,z[k],old[k])
        vals.append(z['value']);gc.collect()
    print('recursion',vals,flush=True)
    # Recalculate settlement by HP write event alone. Hold-out paths and each paired trajectory use a fresh native start.
    lab=Buffered();cnt=Counter();e=read(OUT/'exhaust.gz')
    for s,lines in e['rows']:
        for a,h,l,d in lines:
            frames=lab(seed=s,init=True,actions=a)
            assert sha(raw(frames))==d and replay(frames,cnt)==(l,[h])
    assert cnt['action']==e['c']['action']
    for a in read(OUT/'hold.gz'):
        frames=lab(seed=a['seed'],init=True,actions=a['tape'])
        assert sha(raw(frames))==a['hash'];c=Counter();replay(frames,c);assert a['c']==c
        if 'opt'in a:
            opt=a['opt'];v=lab(seed=a['seed'],init=True,actions=opt['tape'])
            assert sha(raw(v))==opt['digest']and replay(v,Counter())[0]==opt['loss']
    panel=OUT/'pairs';cost={};diag=read(panel/'diagnosis.gz');uses=Counter();steps=0
    for p,d in zip(read(panel/'run.gz'),diag,strict=True):
        s=p['seed'];a=p['arm'];path=panel/f'raw/{s}-{a}.gz'
        assert s in roster and (s,a)not in cost and hashfile(path)==p['digest']
        w=read(path)['w'];assert w['por']['cap']==(192 if a=='P'else 2816)
        assert w['tape']==p['tape']and w['world']==s and w['status']=='BattleVictory'
        v=lab(seed=s,init=True,actions=w['tape'])
        assert sha(raw(v[0]))==seeds[s][2]and v[0]['board']==w['audit_root_public']['board']
        assert ident(opening(v[0]))==roster[s][0]and hands(counts(v[0]['board']['hand']))==roster[s][1]
        hp=64;loss=0
        for y in v[1:]:
            for before,after in y['paid']:
                assert before==hp
                loss+=max(0,before-after);hp=after
        assert hp==v[-1]['settled']==w['settled'][0]['hp']and loss==p['loss']==70-hp
        assert d['seed']==s and d['arm']==a and d['l']==d['u']
        if s%8<7:
            assert p['history']==[x['actual']for x in d['log']]
            assert sum(x['paid']for x in d['log'])==loss
            assert sum(F(x['lo'])for x in d['log'])==F(d['l'])
            for x in d['log']:
                assert F(x['lo'])>=0 and x['lo']==x['hi']
                if x['tag']=='miss':uses[x['pool']]+=1
        cost[s,a]=loss;steps+=len(w['tape'])
    lab.close()
    assert len(cost)==1948
    print('replayed',len(cost),steps,uses,flush=True)
    result=dict(values=vals,baseline=len(cost),steps=steps,groups=uses,checks=v,lock=hashfile(K/'lock.json'),**elapsed(st))
    return result,roster,cost
def tables(roster,cost):
    rr=rows('ROOTS');oh=rows('OPENING');gap=rows('GAP')
    assert len(oh)==13775 and len(rr)==725
    by={k:list(v)for k,v in groupby(oh,key=lambda r:r['root'])}
    data=defaultdict(list)
    for s,c in roster.items():data[c].append(s)
    rates=[]
    for i in range(8):
        lo=hi=total=0
        for g,p in roots(i):
            k=ident(g);a,=[r for r in rr if r['root']==k];assert F(a['weight'])==p
            l,u=F(a['L']),F(a['U']);assert 0<=l<=u
            assert (l==u)==(i!=7)==(a['status']=='EXACT')
            if i<7:assert a['proof']==hashfile(OUT/f'proof/{i}.gz')and [str(l),str(u),'0']==read(OUT/f'proof/{i}.gz')['summary'][k]
            else:
                r=OUT/'slim/8'/('-'.join(map(str,reduced(g)))+'.gz')
                assert hashfile(r)==a['proof']
                b=read(r)['row'];assert F(b[0],RND)<=l<=u<=F(b[1],RND)
            lines=by[k];assert len(lines)==19 and sum(F(v['p'])for v in lines)==1
            for col,z in zip(['L','U'],(l,u)):
                assert sum(F(v['p'])*F(v[col])for v in lines)==z
            for v in lines:
                ids=data[k,v['hand']];assert len(ids)==int(v['n_pairs'])
                for arm in ['P','W']:
                    if ids:assert abs(sum(cost[s,arm]for s in ids)/len(ids)-float(v[arm]))<1e-7
                    else:assert v[arm]=='NA'
            lo+=p*l;hi+=p*u;total+=p
        assert total==1
        if i<7:assert str(lo)==read(OUT/f'reader/{i}.json')['value']
        rates.append((lo,hi))
        for row in gap[2*i:2*i+2]:
            assert F(row['L'])==lo and F(row['U'])==hi
            ids=[s for s in roster if s%8==i]
            if i!=7:assert len(set(Counter(roster[s][0]for s in ids).values()))==1
            assert abs(sum(cost[s,row['arm']]for s in ids)/len(ids)-float(row['mean']))<1e-7
    from tables import evaluate
    for k,v in evaluate().items():
        tmp=io.StringIO();writer=csv.DictWriter(tmp,list(v[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(v)
        assert tmp.getvalue().encode()==(D/(k+'.csv')).read_bytes()
    return [[str(x),str(y)]for x,y in rates]
if __name__=='__main__':
    o,r,c=run()
    if 'partial'not in sys.argv:o['rates']=tables(r,c)
    if 'confirm'in sys.argv:
        put(K/'confirmed.json',o)
        put(K/'review-final.json',dict(done=now(),confirmed=hashfile(K/'confirmed.json'),tables=source(D),program=source(X)))
    print('verified',o['baseline'],o['values'],now(),flush=True)
