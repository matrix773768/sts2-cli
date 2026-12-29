"""Transition revisions shared by the search binary and the public edge checker."""
from env11 import *
from build11 import parent, patch, CLOSED
import types
def revise():
    api=inputs()
    import make2,stitch2,slowqueue2,hang2
    d=parent()
    manifest=read(d.parent/'closed.json')['private']
    def sources(sub):
        result={}
        for p in (d/sub).glob('*.rs'):
            assert digest(p)==manifest['v30/'+sub+'/'+p.name][1]
            result[p.name]=p.read_text()
        return result
    files=sources('engine')
    stitch2.engine(files,make2.local)
    hang2.engine(files,make2.local)
    slowqueue2.engine(files,make2.local)
    s=files['enemies.rs']
    # Shell is refreshed at each side start. The enemy-side Demise tick must
    # finish before the reset. A before-hand hit belongs to the new player side.
    s=make2.patch(s,'        120..=123 => elite_turn(g.enemy, y, m),','''        120..=123 => {
            let budget=y[SHELL];
            elite_turn(g.enemy,y,m);
            if g.enemy==122 {y[SHELL]=budget;}
        }''')
    s=make2.patch(s,'    reset_orb(t);','    if g.enemy==122 {t.x[SHELL]=21;}\n    reset_orb(t);')
    s+=make2.code(HOME/'colony.rs')
    files['enemies.rs']=s
    # A lethal counter on the host's attack interrupts the remaining hits,
    # but leaves a pending spawn and the regular end-of-side draw.
    files['health.rs']=make2.patch(files['health.rs'],
        '                    if g.enemy == 113 && j == 0 {','''                    if g.enemy==PHROG && j==0 && s.x[PH]<2 {
                        o.state.x[FORK]=BROOD;
                    }
                    if g.enemy == 113 && j == 0 {''')+make2.code(HOME/'thorn.rs')
    # Resolve a veto after the random selection. The public binder checks this
    # small set of prints and forbids secondary exhaust triggers.
    files['forced.rs']=make2.patch(files['forced.rs'],'''                assert!(matches!(c.kind,0|2|13|24|26|39|43|50|56));
                let mut t=s;take(&mut t.h,k);add(&mut t.r,k);''','''                let mut t=s;take(&mut t.h,k);
                if c.kind==FEED {
                    assert_eq!(exhaust_draw(&mut t),0);
                }else{
                    assert!(matches!(c.kind,0|2|12|13|19|24|26|29|39|43|50|56));
                    add(&mut t.r,k);
                }''')+make2.code(HOME/'ringing.rs')
    return {'engine/'+name:t for name,t in files.items()}|{'driver/'+k:v for k,v in sources('driver').items()}|{'tree.rs':patch((d/'experiment.rs').read_text())}
def build(tag):
    verify()
    generated=revise()
    import make2
    assert tag.isalnum()
    target=OUT/tag
    assert not target.exists()
    source={k:save(tag+'/'+k,v.encode())for k,v in generated.items()}
    write_new=lambda p,v:save(p.relative_to(OUT),v)
    compile_here=types.FunctionType(make2.b.compile_one.__code__,dict(vars(make2.b),write=write_new))
    options=['--crate-name','combat_math_engine','--cfg','feature="meter"','engine/lib.rs']
    compile_here(target,'tests',['--test',*options,'-o','tests.exe'])
    r=subprocess.run([target/'tests.exe','--test-threads=2'],cwd=target,stdout=-1,stderr=-2)
    save(tag+'/tests.txt',r.stdout)
    info(r.stdout[-365:])
    r.check_returncode()
    compile_here(target,'library',['--crate-type=rlib',*options])
    args=['--extern','combat_math_engine=libcombat_math_engine.rlib']
    compile_here(target,'service',[*args,'driver/main.rs','-o','service.exe'])
    compile_here(target,'tree',['--cfg','full',*args,'tree.rs','-o','tree.exe'])
    files={k:digest(target/k)for k in ['tree.exe','service.exe','tests.exe','tests.txt','libcombat_math_engine.rlib']}
    info(save(tag+'/pin.json',dict(parent=CLOSED,source=source,files=files,compiler=digest(make2.b.TOOL/'bin/rustc.exe'))))
if __name__=='__main__':build(sys.argv[1])
