"""Isolated negative tests of the new Rust checker. Never modify the production study engine."""
from study import *
from build5 import compile5,once
HOOK="""
        if i+1==steps {
            let k=d.map[&s].last;
            let original=d.log[k];
            assert!(original.lo>0&&original.hi==original.lo&&original.a<255);
            for (trial,v)in [
                Proof{lo:original.lo+1,..original},
                Proof{hi:original.hi-1,..original},
                Proof{a:255,..original}].into_iter().enumerate(){
                d.log[k]=v;
                let caught=std::panic::catch_unwind(||{
                    let mut inspect=Checker::default();
                    inspect.marked.resize(d.log.len(),0);
                    inspect.certify(g,&d,s,d.log.len(),3);
                });
                d.log[k]=original;
                assert!(caught.is_err());
                println!("NEG {trial} 1");
            }
        }
"""
def build():
    lock();src=OUT/'build/b';d=OUT/'build/neg';assert not d.exists()
    for n in ['definitions5.rs','facts5.rs','online5.rs']:save(d/n,(src/n).read_bytes())
    code=(src/'serve.rs').read_text('utf8')
    anchor='        check.marked.resize(d.log.len(),0);'
    save(d/'serve.rs',once(code,anchor,HOOK+anchor).encode())
    args=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    print(save(d/'meta.json',dict(source=digest(d/'serve.rs'),sha=digest(d/'serve.exe'),cmd=args,parent=digest(src/'serve.rs'))))
def run():
    lock();groups=[];pop=rows('panel');exe=OUT/'build/neg/serve.exe'
    assert digest(exe)==get('build/neg/meta.json')['sha']
    import tempfile
    with tempfile.TemporaryFile(dir=OUT/'qa')as log,subprocess.Popen([exe,G1],stdin=-1,stdout=-1,stderr=log,env=dict(os.environ,MODELS_N5=old.weights(MODELS),RUST_MIN_STACK='33554432'))as p:
        for ix,h in [(189,2),(88,3),(404,2),(511,4),(132,3),(135,2),(137,2),(138,3)]:
            x,qs=read('panel',ix);q=qs[h];r=pop[ix%128]
            sig=sha(raw([r['entry'],q['s']]))
            v=solve(p,r,q,BASIC);u=get('main/'+sig+'.gz')
            assert v['RC']==u['RC']and [k[:22]for k in v['RS']]==[k[:22]for k in u['RS']]
            assert v['NEG']==[[0,1],[1,1],[2,1]]
            groups.append((ix,h,v['NEG']))
        p.stdin.close()
        assert p.wait()==0
        log.seek(0);notices=log.read().decode('utf8')
    assert notices.count('panicked')==3*len(groups)
    save('qa/negative.gz',dict(roots=groups,rejected=3*len(groups),notices=notices))
    print(len(groups),notices.count('panicked'))
if __name__=='__main__':
    for op in sys.argv[1:]:globals()[op]()
