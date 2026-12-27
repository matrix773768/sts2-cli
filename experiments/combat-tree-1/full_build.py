"""Compile a separate chance-complete host. The sampled baseline stays frozen."""
from compile_tree import *
def full_source():
    s=src()
    s=s[:s.index('fn merge_t(')]+s[s.index('struct ArmT'):]
    s=s[:s.index('    // Try the full grouped')]+s[s.index('    fn backup(&mut self'):]
    s=s[:s.index('    fn search(&mut self,mode:')]+'}\n'+(HOME/'src/full.rs').read_text()+s[s.index('\nfn replay_t('):]
    def swap(a,z):
        nonlocal s
        s=b.replace(s,a,z)
    swap('struct MeterT{gen:', 'struct MeterT{work:usize,limit:usize,shallow:usize,raw:usize,fin:usize,issue:u8,gen:')
    swap('z:MeterT::default()', 'z:MeterT{limit:nr,..MeterT::default()}')
    swap('if self.nodes.len()>22000{return None}','if self.nodes.len()>65000{self.z.issue=4;return None}')
    swap('self.cached.len()<15000','self.cached.len()<40000')
    swap('if telegraph(self.t.p.game,&s).0>170{return None}', '''if telegraph(self.t.p.game,&s).0>170{self.z.issue=5;return None}
        if self.z.work>=self.z.limit{self.z.issue=1;return None}
        self.z.work+=1;''')
    swap('old.stats.cuts as u128]{write!', '''old.stats.cuts as u128,z.work as u128,z.shallow as u128,z.fin as u128,z.raw as u128,z.issue as u128]{write!''')
    swap('if count>0 && q.z.abort==0','if count>0 && q.z.abort!=2')
    # Visitor records include costs for unaccelerated replay, never an outer stream in planning.
    return s
def create(label):
    d=OUT/label;d.mkdir()
    save(d/'experiment.rs',full_source().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':create(sys.argv[1])
