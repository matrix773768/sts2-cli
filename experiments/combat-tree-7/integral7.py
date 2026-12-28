"""Auxiliary graph only for post hoc repricing. Non-negative unresolved tails stay open."""
from audit7 import *
from suffix7 import frozen
from build5 import once,compile5
def compile_flow(tag):
    pins();d=OUT/'build'/tag;parent=R4/'build/v1'
    assert not d.exists()and tag.startswith('oracle')
    for n in ('definitions5.rs','facts5.rs','online5.rs'):save(d/n,(parent/n).read_bytes())
    parent_file=parent/'serve.rs';source=parent_file.read_text('utf8')
    body=(HOME/'flow7.rs').read_text('utf8')
    save(d/'flow7.rs',(HOME/'flow7.rs').read_bytes())
    source=once(source,'pub(super) fn execute(){',body+'\npub(super) fn execute(){')
    source=once(source,'"tree4"=>execute4','"archive7"=>archive7(&g,&net,&mut x),\n            "tree4"=>execute4')
    save(d/'serve.rs',source.encode())
    begin=elapsed()
    command=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    save(d/'meta.json',dict(tag=tag,parent=digest(parent_file),source=digest(d/'serve.rs'),sha=digest(d/'serve.exe'),cmd=command,seconds=elapsed()-begin))
    print('built alternate',tag,elapsed()-begin)
def flow(p,r,s,b,m,cap,w,h,first):
    v=ask(p,r,'archive7',[*old.cfg(m,b),*s,cap,w])
    n,width,links,censored,branches,net=v['GT'][0]
    graph=v['GF'];assert n==len(graph) and width>=n and n<=cap
    assert graph[0][1]==code(s) and path([0]+graph[0][2:4])==first
    for i,x in enumerate(graph):
        assert x[0]==i+1 and len(x)>=8 and len(x)%2==0
        assert x[5]==sum(x[7::2]) and all(0<a for a in x[7::2]) and all(-1<=j<=width for j in x[6::2])
    open_now=set();memo={}
    def read(i):
        if i==0:return F(),F(),0,F()
        if i<0 or i>n:return F(),F(1),0,F()
        if i in memo:return memo[i]
        if i in open_now or len(open_now)>=128:raise OverflowError('cycle')
        open_now.add(i);x=graph[i-1]
        total=F(x[4]);missing=F();worst=1;drinks=F(sum(a in DRINK for a in path([0]+x[2:4])))
        for j,q in zip(x[6::2],x[7::2]):
            a,c,y,d=read(j)
            total+=F(q,x[5])*a;missing+=F(q,x[5])*c;worst=max(worst,y+1);drinks+=F(q,x[5])*d
        open_now.remove(i)
        memo[i]=(total,missing,worst,drinks)
        return memo[i]
    info=dict(n=n,vertices=width,censored=censored,events=branches,clock_ns=net,links=links,cap=cap,max_atoms=w)
    try:
        total,miss,steps,items=read(1)
        assert 0<=miss<=1 and len(memo)==n
        reason='truncated'if miss else 'depth' if steps+h>128 else ''
        info.update(floor=str(total),unresolved=str(miss),old=''if reason else str(total),
             drinks=''if reason else str(items),height=steps,reason=reason)
    except OverflowError:
        info.update(floor='0',unresolved='1',old='',drinks='',height='',reason='cycle')
    return dict(info=info,graph=v)
def plan():
    z=lock();n=completed();cases={};calls=[]
    for ix in range(n):
        verified=get(f'verified/{ix}.gz')
        if not any(x['source']in (1,5,6)for x in verified):continue
        q=get(destination(ix));states=get(f'cold/v{n}/{ix}.gz')['states']
        for x in verified:
            if x['source']not in (1,5,6):continue
            name=x['name'];k=x['step'];v=q['games'][x['base']]
            point=next(t for t in states if t['name']==name)
            _,b,m=z['program'][name];s=point['s']
            sig=sha(raw([q['entry'],s,b,m,k]))
            row=dict(i=q['i'],entry=q['entry'],s=s,b=b,m=m,first=path(v['T'][k]),h=k)
            assert cases.setdefault(sig,row)==row
            calls.append(dict(ix=ix,name=name,source=x['source'],case=sig,first=row['first'],guarantee=x['guarantee'],
                   new=x['value'],lower=x['fixed_L'],paid=x['paid'],enc=x['enc'],i=q['i'],k=q['k']))
    assert len(calls)==get('check/witness.json')['strict']
    save('value/tasks.gz',dict(cases=cases,calls=calls));print('strict',len(calls),'distinct',len(cases))
def initial():
    z=lock();cases=get('value/tasks.gz')['cases'];roster=past('pool.gz');at=elapsed()
    def worker(w,items):
        with ref()as alt,old.serve('v1',MODELS)as v1:
            for sig in items:
                t=cases[sig];r=roster[t['i']];assert r['entry']==t['entry']
                f=OUT/'value'/'independent'/(sig+'.gz')
                if f.is_file():continue
                v=frozen(v1,Reader(alt,r),t['s'],t['b'],t['m'],1200,t['h'],t['first'])
                save(f,v)
                if not v['info']['cost']:print('open',sig[:9],v['n'],round(elapsed()-at))
    schedule(list(cases),5,worker)
    print('closed',sum(bool(get(f'value/independent/{s}.gz')['info']['cost'])for s in cases),'of',len(cases))
def batch(tag,cap,workers):
    lock();items=get('value/tasks.gz');records=items['cases'];pop=past('pool.gz');at=elapsed()
    cap=int(cap);workers=int(workers);assert 1<=workers<=5
    def worker(w,tasks):
        with serve(tag)as p:
            for sig in tasks:
                x=records[sig];r=pop[x['i']]
                dest=OUT/'value'/str(cap)/(sig+'.gz')
                if dest.is_file():continue
                assert r['entry']==x['entry']
                f=flow(p,r,x['s'],x['b'],x['m'],cap,12000,x['h'],x['first'])
                old=get(f'value/independent/{sig}.gz')['info']['cost']
                if old:assert old==f['info']['old']
                save(dest,f)
                print(sig[:8],cap,f['info']['n'],f['info']['old']or f['info']['reason'],round(elapsed()-at))
    todo=list(records)
    for g in levels():
        if g>=cap:continue
        todo=[s for s in todo if not get(f'value/{g}/{s}.gz')['info']['old']]
    print('tasks',len(todo));schedule(todo,workers,worker)
def levels():return sorted(int(q.name)for q in (OUT/'value').iterdir()if q.name.isdigit())
def test(tag):
    with serve(tag)as p:
        r,s,z=pilot.diagnostic(392);q=flow(p,r,s,58,0,6000,12000,1,z['opts'][0]['path'])
        assert q['info']['old']==z['summary']['base'];print(q['info'])
        save(f'check/{tag}-392.gz',q)
        for i,k,b,h in ((7,0,24,3),(4,2,58,1)):
            r=group('pilot')[i];v=get(f'scan/{i}-{k}.gz')['games'][str(b)];s=old.roots(v)[h]['s']
            f=flow(p,r,s,b,0,2000,12000,h,path(v['T'][h]))
            assert f['info']['old']==get(f'recheck/price/{i}-{k}-{b}-{h}.gz')['info']['cost']
            print(f['info']);save(f'check/{tag}-case-{i}.gz',f)
def unresolved(tag,cap):
    with serve(tag)as p:
        for b in (12,24):
            r=group('pilot')[23];v=get(f'scan/23-3.gz')['games'][str(b)];s=old.roots(v)[4]['s']
            dest=f'recheck/observer{cap}/{b}.gz'
            if (OUT/dest).exists():continue
            f=flow(p,r,s,b,0,int(cap),12000,4,path(v['T'][4]))
            save(dest,f);print(b,f['info'],watch())
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
