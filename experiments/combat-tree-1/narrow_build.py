"""Add an exact one-layer mu control and targeted menu widening."""
from full_build import *
def narrow_source():
    s=full_source()
    def swap(a,z):
        nonlocal s
        s=b.replace(s,a,z)
    swap('include_disposals: bool,','include_disposals: bool, early_choice:bool,')
    swap('include_disposals: false,','include_disposals: false,early_choice:false,')
    swap('self.root = s;', 'self.early_choice=false;self.root = s;')
    swap('self.visit(m.state, word, len + 1, spent, child)','self.early_choice|=m.state.x[CHOICE]>0;self.visit(m.state, word, len + 1, spent, child)')
    swap('struct MeterT{work:', 'struct MeterT{aug:usize,switches:usize,slow:usize,work:')
    swap('nr:usize,ni:usize,','narrow:bool,nr:usize,ni:usize,')
    swap('nr,ni,width,fixed:','narrow:matches!(mode,"W"|"B"),nr,ni,width,fixed:')
    swap('let menu=inventory(&mut self.t.p,s,if root{11}else{self.width-1},180)?;', '''if self.narrow && !root{
            let (f,free,slow)=mu_status(&mut self.t.p,s)?;
            self.z.slow+=usize::from(slow);
            self.z.gen+=t.elapsed().as_nanos();
            let v=if free{self.t.price(f)}else{i64::from(f.spent)*1000};
            // The second identical cell is an internal availability flag only.
            // vertex() truncates to one before emission and selection.
            let m=vec![(f,v);1+usize::from(free)];
            if self.use_cache{self.cached.insert(s,m.clone());}
            return Some(m)
        }
        let menu=inventory(&mut self.t.p,s,if root{11}else{self.width-1},180)?;''')
    swap('let menu=self.menu(s,parent.is_none())?;', 'let mut menu=self.menu(s,parent.is_none())?;if self.narrow&&level>0{menu.truncate(1)}')
    swap('if uniform{return Some(())}', 'if self.narrow{self.widen(frac,mode=="B");return Some(())} if uniform{return Some(())}')
    swap('z.issue as u128]{write!', 'z.issue as u128,z.aug as u128,z.switches as u128,z.slow as u128]{write!')
    swap('fn replay_t(', (HOME/'src/narrow.rs').read_text()+'\nfn replay_t(')
    return s
def compile_narrow(label):
    d=OUT/label;d.mkdir()
    save(d/'experiment.rs',narrow_source().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':compile_narrow(sys.argv[1])
