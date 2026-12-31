"""Independent fractions and state-by-state verification of selected additional deployments."""
from staged_test import *
import verify_sea as exact
ALT=W/'spot'
def spec():
    at=check_stage()['hp']
    roots={(int(u['a']),u['hp']):F(u['value'])for u in rows(OLD/'SEA-ROOTS.csv')}
    assert len(roots)==252
    for engine,modes,source,loc in [('online',[V,H,MC],'REPLAN',Z),('stage',['N32','P32'],'STAGED',S)]:
        table=rows(DOC/(source+'-ROOT.csv'))
        for m in modes:
            eligible=[u for u in table if u['method']==m]
            chosen={(a,at[0])for a in BATCH}
            for field in ('gain','R'):
                for which in (min,max):
                    v=which(eligible,key=lambda r:float(r[field]))
                    chosen.add((int(v['a']),v['hp']))
            for a,hp in sorted(chosen):
                v,=[q for q in eligible if int(q['a'])==a and q['hp']==hp]
                yield (a,hp,engine,m,roots[a,hp],float(v['J']),loc)
def prepare():
    cases=list(spec());print(len(cases))
    stamp('LOCK-ALT-PROOF',dict(keys=[(a,hp,e,m) for a,hp,e,m,*_ in cases],why='first ordered HP pair for each cell, best and worst change and regret at each method'),
        [DOC/'REPLAN-ROOT.csv',DOC/'STAGED-ROOT.csv',S/'stage.exe',Z/'online.exe',OLD/'SEA-ROOTS.csv'])
def proofs(i=0,total=1,report=False):
    ALT.mkdir(exist_ok=True)
    methods=read(DOC/'LOCK-ALT-PROOF.json')
    cases=list(spec())
    assert methods['plan']['keys']==[[a,hp,e,m]for a,hp,e,m,*_ in cases]
    marker='    assert digest(exe)==read(OLD/\'LOCK-SEA.json\')[\'sha256\'][exe.relative_to(R.parent).as_posix()]'
    src=once(inspect.getsource(exact.test),marker,"    assert digest(exe)==methods['hashes'][exe.relative_to(R.parent).as_posix()]")
    result=[]
    for j,(a,hp,e,m,opt,value,folder)in enumerate(cases):
        if j%total!=i:continue
        if now()>=HAND and not report:return
        if report:assert (ALT/f'{a}-{hp.replace(".","_")}-{m}.ok').exists()
        env=dict(vars(exact),ROOT=ALT,A=folder,methods=methods)
        exec(src,env)
        item=env['test'](a,hp,e,m,opt,value)
        assert float(F(item['cost']))-value<1e-8 and item['err']<1e-8 and item['err_p']<1e-11
        result.append(item)
        print(j,a,hp,m,item['n'],now(),flush=True)
    if report:
        assert len(result)==len(cases)
        save(DOC/'ADDITIONAL-PROOFS.csv',result)
        print(len(result),sum(r['n']for r in result),max(v['err']for v in result))
if __name__=='__main__':
    if sys.argv[1]=='lock':prepare()
    if sys.argv[1]=='report':proofs(report=True)
    if sys.argv[1]=='run':proofs(*map(int,sys.argv[2:]))
