"""Secondary ablation after seeing primary outcomes. Prospective schedule on new environment tapes, same DEV masters."""
from score7 import *
from build5 import once,compile5
from attest7 import confirm
LABELS=['B','R','G','Gc','T','Z','Zc','Zf','Tc']
PAIRS=[('T','B'),('Tc','T'),('Z','B'),('Z','Zc'),('Zc','T'),('Zf','T'),('Z','Zf'),('G','B'),('Gc','B'),('G','Gc'),('G','R'),('R','B')]
FLAGS=dict(T=8192,Z=15360,Zc=15360,Zf=11264,Tc=11264)
def build(tag):
    z=lock();g=OUT/'build/g';d=OUT/'build'/tag
    assert tag.startswith('ablate') and not d.exists()
    for f in ('definitions5.rs','facts5.rs','online5.rs'):save(d/f,(g/f).read_bytes())
    s=(g/'serve.rs').read_text('utf8')
    # The short-circuit test runs AFTER the chance calculation and billing.
    src=once(s,'&& self.zero7(a,src,p)?{','&& self.zero7(a,src,p)? && self.cfg.flags&32768==0{')
    save(d/'serve.rs',src.encode());time0=elapsed()
    cmd=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    save(d/'meta.json',dict(tag=tag,sha=digest(d/'serve.exe'),source=digest(d/'serve.rs'),parent=digest(g/'serve.rs'),cmd=cmd,seconds=elapsed()-time0))
    print('compiled secondary',tag)
def one(p,r,key,label):
    if label=='B':return game(p,r,key,param(),log=0)
    if label in ('R','G','Gc'):return script(p,r,key,dict(R=8,G=93,Gc=-93)[label],58)
    opt=FLAGS[label];config=old.cfg()
    config[-1]=(opt<<16)+(32768 if label in ('Zc','Tc')else 0)
    v=ask(p,r,'game7',[*config,*child.scope(opt),key,0,0]);check(v)
    assert take(v)==None or v['J7'][-1][16:19]==[0,0,0]
    return v
def smoke(tag):
    lock()
    with serve(tag)as p,serve('g')as g:
        for i in (0,7,16,23):
            r=group('pilot')[i];key=limit_key(r,0)
            for u in ('Z','Gc','Zf'):
                a=one(p,r,key,u);b=one(g,r,key,u)
                assert old.tape(a)==old.tape(b)and a['B']==b['B']
            a=one(p,r,key,'Tc');b=one(p,r,key,'T')
            assert old.tape(a)==old.tape(b)
    print('historical g matching and unused free control passed')
def register(tag):
    z=lock();pop=past('pool.gz');base=OUT/'debit'
    assert completed()==4096 and not (base/'plan.json').is_file()
    keys=[[i,k,makekeys(r,k,'control-2'),r['entry']]for k in range(16)for i,r in enumerate(pop)]
    banned={x[2]for x in z['grid']+past('lock.json')['grid']+prev('lock.json')['roster']['test']}
    assert len({x[2]for x in keys}-banned)==2048
    remaining=14100-elapsed7()
    # Empirical throughput from the primary comparison. Reserve final audits,
    # at least 3000s for pricing, readback and seal even after the supplement.
    reference=get('wave/2.json')
    estimate=reference['elapsed']*len(LABELS)/len(EXT)*1.22
    n=2048 if estimate+3000<remaining else 1024 if estimate/2+3000<remaining else 0
    plan=dict(note='Post-primary supplemental cost-only control. No new independent worlds, no policy promotion.',
        tag=tag,program=digest(HOME/'debit7.py'),engine=digest(OUT/f'build/{tag}/serve.exe'),keys=keys[:n],
        start=now(),remaining_s=remaining,estimate=estimate,n=n,labels=LABELS,contrasts=PAIRS,
        primary='Z versus Zc. Secondary G versus Gc. Check Tc exactly equals T. No independent selection on these keys.',
        flags=FLAGS,lock=digest(OUT/'lock.json'))
    print(save('debit/plan.json',plan),n,remaining,estimate)
def plan_debit():
    q=get('debit/plan.json');lock();assert q['n'] and q['program']==digest(HOME/'debit7.py')
    assert digest(OUT/'build'/q['tag']/'serve.exe')==q['engine']
    return q
def run():
    q=plan_debit();pop=past('pool.gz');at=elapsed()
    def worker(w,items):
        with serve(q['tag'])as p:
            game(p,pop[0],0,param(),8)
            for ix in items:
                f=OUT/f'debit/games/{ix}.gz'
                if f.exists():continue
                i,k,key,e=q['keys'][ix];r=pop[i]
                assert r['entry']==e and key==makekeys(r,k,'control-2')
                games={name:one(p,r,key,name)for name in rotate(LABELS,ix)}
                assert games['Tc']['B']==games['T']['B']and old.tape(games['Tc'])==old.tape(games['T'])
                pair(games['B'],games['T'])
                save(f,dict(ix=ix,i=i,k=k,key=key,games=games))
                if ix%256==0:print(ix,elapsed()-at,watch())
    schedule(range(q['n']),6,worker)
    save('debit/time.json',dict(elapsed=elapsed()-at,n=q['n'],time=now()))
def cold():
    z=plan_debit();pop=past('pool.gz');at=elapsed();totals=Counter()
    def worker(w,items):
        with old.serve('v35p')as tr,serve('g')as g,old.serve('v1',MODELS)as v1,ref()as alt:
            for ix in items:
                f=OUT/f'debit/cold/{ix}.gz'
                if f.exists():continue
                i,k,key,e=z['keys'][ix];r=pop[i];c=Counter();cache=set()
                x=get(f'debit/games/{ix}.gz');assert x['key']==key and x['ix']==ix and x['i']==i and x['k']==k
                assert r['entry']==e and list(x['games'])==rotate(LABELS,ix)
                for a,v in x['games'].items():
                    ss=trace(tr,r,key,v);assert old.check(v)
                    c['games']+=1;c['segment']+=len(ss)
                    assert v['B'][0][3]==sum(x in DRINK for x in flat(v))
                    if ix%97==0 and a in ('G','Gc','Z','Zf'):
                        u=one(g,r,key,a)
                        assert old.tape(u)==old.tape(v)and u['B']==v['B']
                        c['archive_g']+=1
                    if a in FLAGS:
                        h=take(v)
                        if h!=None:
                            c['policies']+=1
                            sig=sha(raw([ss[h:],v['K7'],v['J7'][-1],old.tape(v)[h:]]))
                            if sig not in cache:
                                u=confirm(g,v1,alt,r,ss[h],child.scope(FLAGS[a]),58,0,v['J7'][-1],(v,h,ss))
                                assert F(u['value'])==0 and u['resource']==0;c.update(u['counts']);cache.add(sig)
                            else:c['shared']+=1
                save(f,c)
                if ix%512==0:print(ix,elapsed()-at)
    schedule(range(z['n']),4,worker)
    for i in range(z['n']):totals.update(get(f'debit/cold/{i}.gz'))
    assert totals['games']==z['n']*len(LABELS)
    save('check/debit.json',totals);print(totals)
def summary():
    q=plan_debit();n=q['n'];by=[];out=[]
    for i in range(n):
        x=get(f'debit/games/{i}.gz')['games']
        assert x['Tc']['B']==x['T']['B']and old.tape(x['Tc'])==old.tape(x['T'])
        by.append({a:flatten(v)for a,v in x.items()})
    for a,b in PAIRS:
        stats=compare(None,by,a+' vs '+b,[(a,b)],'all',range(128))
        delta=[s[b]['cost']-s[a]['cost']for s in by]
        means=[sum(delta[i::128])/(n//128)for i in range(128)]
        assert sum(delta)/n==stats['mean'] and min(means)==stats['worst'] and max(means)==stats['best']
        stats.update(arm=a,base=b,paid=sum(delta),source=sum(t[a]['applied']for t in by),novel=sum(t[a]['novel']for t in by),leaves=sum(t[a]['leaves']for t in by))
        print(stats['name'],sum(delta),stats['changed'],stats['gain'],stats['harm'],stats['mean'],stats['low'],stats['high'])
        out.append(stats)
    table('DEBIT.csv',out)
if __name__=='__main__':
    if sys.argv[1]in ('build','smoke','register'):globals()[sys.argv[1]](sys.argv[2])
    else:
        for name in sys.argv[1:]:globals()[name]()
