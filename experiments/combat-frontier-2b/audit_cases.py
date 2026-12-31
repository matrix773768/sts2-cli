"""Do the existing follow-ups repair the four largest opening failures? Diagnostic only."""
from audit_opening import *
import verify_sea as prior
import types,inspect
from audit_alt import S,Z,V,H
BOX=W/'review'/'adverse'
def chosen():
    data=list(rows(DOC/'OPENING-EXTREMES.csv'))
    return [max((p for p in data if p['m']==m and p['rank']==k),key=lambda x:float(x[k]))
            for m in ['D21','A21']for k in ['R','impact']]
def emit(a,hp,exe,m,opt,expect,folder):
    spec=read(DOC/'LOCK-ALT-PROOF.json')
    policy_hash=spec['hashes'][(folder/(exe+'.exe')).relative_to(R.parent).as_posix()]
    assert policy_hash==digest(folder/(exe+'.exe'))
    marker="    assert digest(exe)==read(OLD/'LOCK-SEA.json')['sha256'][exe.relative_to(R.parent).as_posix()]"
    s=inspect.getsource(prior.test);assert s.count(marker)==1
    env=dict(vars(prior),ROOT=BOX/'physical',A=folder,policy_hash=policy_hash)
    exec(s.replace(marker,'    assert digest(exe)==policy_hash'),env)
    receipt=env['test'](a,hp,exe,m,opt,expect)
    assert abs(float(F(receipt['cost']))-expect)<1e-8
    return receipt['n']
def inspect_one(r):
    safe()
    a=int(r['a']);hp=r['hp'];hstr=r['hand']
    out=BOX/f"{a}-{hp}.json"
    if out.exists():return read(out)
    g,=[v for v in op.roots(19)if hp==f'{v[1]}.{v[2]}']
    hands,total=op.draws(a,g[-1],op.deck(a))
    hand,bag,w=next(z for z in hands if op.hand(z[0])==hstr)
    assert F(w,total*12)==F(r['arrival'])
    ref=next(q for q in rows(OLD/'SEA-ROOTS.csv')if int(q['a'])==a and q['hp']==hp)
    depth=int(ref['depth']);tag='k'+str(op.width(a,depth))
    assert digest(location(tag))==read(OLD/'LOCK-CACHE.json')['sha256'][location(tag).relative_to(R.parent).as_posix()]
    with closing(Packed(tag))as lab:
        lo,hi,rem,top,_,_,menu,_=lab.call(1,a,depth,g,bag,hand,3,0,True)
        assert lo==hi==r['opt'] and op.show(top)==r['ideal']
        assert peak(lab.p)<5.5e9
    result=[]
    for m in ('D21','A21','P32','N32',H,V):
        if m in ('D21','A21'):
            base=W
        else:
            engine,group,folder=('stage','STAGED',S)if m in ('P32','N32')else('online','REPLAN',Z)
            expected,=[q for q in rows(DOC/(group+'-ROOT.csv'))if q['hp']==hp and q['method']==m and int(q['a'])==a]
            emit(a,hp,engine,m,F(ref['value']),float(expected['J']),folder)
            base=BOX
        read0=types.FunctionType(policy.__code__,dict(policy.__globals__,W=base))
        action,fee,value=read0(a,g,m)[hand]
        p,x,y=menu[action]
        assert p==fee and F(x)<=value
        first=F(x)-F(lo);upper=(min(F(y),value)if y!='inf'else value)-F(lo)
        dif=value-F(lo)
        assert dif>=upper>=first>=0
        result.append(dict(reference=r['m'],rank=r['rank'],a=a,hp=hp,hand=hstr,p=r['arrival'],m=m,
            word=op.show(action),ideal=r['ideal'],paid=fee,regret=float(dif),first=float(first),upper=float(upper),
            exact=str(value),opt=lo))
    dump(out,result)
    return result
if __name__=='__main__':
    (BOX/'physical').mkdir(parents=True,exist_ok=True)
    tasks=chosen()
    if sys.argv[1]=='run':
        for r in tasks[int(sys.argv[2])::2]:
            z=inspect_one(r)
            print([(u['a'],u['m'],round(u['regret'],3))for u in z],flush=True)
    elif sys.argv[1]=='summary':
        results=[u for q in tasks for u in read(BOX/(q['a']+'-'+q['hp']+'.json'))]
        assert len(results)==24
        save(DOC/'OPENING-CASES.csv',results)
