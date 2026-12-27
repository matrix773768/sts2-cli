"""Layer the iteration on the pinned NNUE-2 assembler. Compile offline."""
from env3 import *
import build1 as b
import importlib.util
sys.path.insert(0,str(P2))
spec=importlib.util.spec_from_file_location('builder_nnue2',P2/'build.py')
build=importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
env1.OUT,env1.DOC=OUT,DOC
def source():
    s=build.source()
    assert s==(PREV/'r2/experiment.rs').read_text('utf8')
    def replace(a,z):
        nonlocal s
        s=b.replace(s,a,z)
    replace(b.part(s,'fn suffix(','fn feature(g:&Game,f:Front)'),(HOME/'src/iteration.rs').read_text('utf8')+'\n')
    replace(b.part(s,'fn lesson(','// Only the current public game'),'\n')
    replace('let f = cheap10(&mut self.p, s)?;', 'let f=teacher(&mut self.p,s,self.net,self.c.eval==9)?;')
    replace('let mut fee = 0i64;\n        for _ in 0..64 {','let mut fee = 0i64;\n        for _ in 0..97 {')
    replace('f = self.default(s)?;', 'f = self.default(s)?;witness(s,f,fee/1000);')
    replace('if arm=="T1"{c.eval=0}', 'if arm=="TG"{c.eval=9} if arm=="T1"{c.eval=0}')
    replace('matches!(arm,"T4"|"T")','matches!(arm,"T4"|"T"|"TG")')
    replace('assert!(file.is_none()||!ENHANCED.get());','assert_eq!(&std::fs::read(&args[1]).unwrap()[..5],b"NN2PC");')
    replace('"train"=>lesson(&g,initial,&mut x,file.as_mut().unwrap()),','''"collect"|"label"=>flight(&g,initial,&net,&mut x,file.as_mut(),cmd=="collect"),
            "value"=>investigate(&g,initial,&net,&mut x),
            "cross"=>cross(&g,initial,&net,&mut x),
            "bench"=>benchmark(&g,initial,&net,&mut x),''')
    replace('"trace"=>{','"trace"|"play"=>{')
    replace('let mut rng=stream(0,num(&mut x),0);','''let mut rng=if cmd=="play"{s=read_state(&mut x);stream(num(&mut x),num(&mut x),12)}else{stream(0,num(&mut x),0)};''')
    return s
def make(label):
    guard()
    d=OUT/label
    d.mkdir()
    save(d/'experiment.rs',source().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':make(sys.argv[1])
