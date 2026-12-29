"""Compile both public storage codecs into one instance of the E58 solver."""
from engine12 import *
import build9 as b9
import inspect
BUILD=OUT/'unified'
SRC12=BUILD/'source'
def splice(src,a,b,new):
    i=src.index(a);j=src.index(b,i)
    return src[:i]+new+src[j:]
def joined():
    src=engine()
    src=once(src,'mod solver {','pub(crate) mod solver {')
    src=once(src,'fn main(){solver::execute()}','pub(crate) fn compact(){solver::execute()}')
    src=once(src,'fn survival12(&mut self,index:u64){','fn solve12(&mut self,index:u64){\n    self.branch2();')
    src=once(src,'        q.branch2();\n        q.survival12(salt);','        q.solve12(salt);')
    src=once(src,"struct Search2<'a>{","struct Search2<'a>{\n    pool12:Option<Store>,grid12:Vec<Vec<i64>>,")
    src=once(src,'first:Instant::now(),data:setup','pool12:None,grid12:vec![],first:Instant::now(),data:setup')
    src=once(src,'        let h=v.intern(s);','''        v.install12(s);
        v
    }
    fn install12(&mut self,s:State){
        let v=self;
        let h=v.intern(s);''')
    src=once(src,'        v.z.first=v.first.elapsed().as_nanos();\n        v','        v.z.first=v.first.elapsed().as_nanos();')
    key='if !root && telegraph(self.data.p.game,&s).0>170'
    src=once(src,key,'if self.pool12.is_some(){return self.list12(id,root)}\n        '+key)
    key='fn law2(&mut self,id:usize,f:Front)->Option<Vec<Outcome>>{'
    src=once(src,key,key+'\n        if self.pool12.is_some(){return self.rows12(f)}')
    key='fn representatives(&mut self,law:&[Outcome])->Vec<usize>{'
    src=once(src,key,key+'\n        if self.pool12.is_some(){return law.iter().map(|r|r.id).collect()}')
    key='fn enrich(&mut self,i:usize)->Option<()>{'
    # Wide form inserts extra root proposals on first visit. No second pass.
    src=once(src,key,key+'\n        if self.pool12.is_some(){return Some(())}')
    src=src.replace('telegraph(self.data.p.game,s).0','self.danger12(s)')
    src=once(src,'fn correction12(initial:usize,','fn correction12(grid:&mut Vec<Vec<i64>>,initial:usize,')
    src=once(src,'print!("R12 {stage} {k}");','let mut row=vec![stage as i64,k as i64];')
    src=once(src,'print!(" {} {h}",ids[j]);','row.extend([ids[j]as i64,h as i64]);')
    src=once(src,'            println!();\n        }\n        let mut score','            grid.push(row);\n        }\n        let mut score')
    src=once(src,'let best=correction12(r.win,&costs,index,|i,salt|{','''let mut extended=self.pool12.as_mut();
    let best=correction12(&mut self.grid12,r.win,&costs,index,|i,salt|{
        if let Some(pool)=extended.as_mut(){return pool.sample(fronts[i].path as usize,salt)}''')
    key='    println!("U12 {} {best} {steps} {} {}",r.win,memo.len(),stats.edges);'
    src=once(src,key,'''    if let Some(pool)=extended{
        pool.risk.push(vec![r.win as i64,best as i64,pool.steps as i64]);
    }else{
        for row in &self.grid12{print!("R12"); for x in row {print!(" {x}")} println!();}
    '''+key+'\n    }')
    src=once(src,'pub(super) fn execute(){',(HOME/'bridge12.rs').read_text()+'\npub(super) fn execute(){')
    pred='lo<=hi+1e-7 && sum>=lo-1e-7 && sum<=hi+1e-7'
    src=once(src,'assert!('+pred+');','assert!('+pred+', "interval {lo} {sum} {hi} {i} {j}");')
    return src
def host():
    s=(nine.HERE/'tree9.rs').read_text()
    s=once(s,'mod e58;','mod math12;mod por12;mod wide12;')
    s=once(s,'e58::decide(pos.clone(),depth,fuel,q["inspect"]==true,q["trace"]==true,q["closed"]==true)?','math12::solver::quote12(pos.clone(),q["inspect"]==true,q["trace"]==true,q["closed"]==true,rows.iter().filter(|v:&&V|!v["s"].is_null()).count()as u64,depth,fuel)?')
    return once(s,' nn9::init();',' if std::env::args().len()>1{return math12::compact()}\n nn9::init();')
def stage():
    bind=lambda fn:types.FunctionType(fn.__code__,dict(vars(b9),BASE=BUILD,SRC=SRC12,SIM9=BUILD/'rules',put=put))
    put=types.FunctionType(b9.put.__code__,dict(vars(b9),BASE=BUILD))
    v=bind(b9.stage)()
    k='crates/sts2-core/src/algebra9.rs'
    loc=BUILD/'rules'/k
    point='  StrikeIronclad|DefendIronclad|Bludgeon|IronWave|TwinStrike=>(),'
    data=once(loc.read_text(),point,point+'\n'+(HOME/'prints12.inc').read_text())
    put(loc,data.encode())
    v['rules'][k]=digest(loc)
    def overlay(key,data):
        put(SRC12/key,data)
        v['src'][key]=digest(SRC12/key)
    overlay('src/bin/tree9.rs',host().encode())
    overlay('src/bin/math12.rs',joined().encode())
    for k in ('wide12.rs','por12.rs'):overlay('src/bin/'+k,(HOME/k).read_bytes())
    for k,data in revised().items():
        if k.startswith('engine/'):overlay(k,data.encode())
    overlay('engine/Cargo.toml',b'[package]\nname="combat_math_engine"\nversion="0.1.0"\nedition="2021"\n[lib]\npath="lib.rs"\n[features]\nmeter=[]\n')
    s=(SRC12/'Cargo.toml').read_text()
    overlay('Cargo.toml',once(s,'[dependencies]','[dependencies]\ncombat_math_engine={path="engine",features=["meter"]}').replace('opt-level=2','opt-level=3\noverflow-checks=true').encode())
    s=(SRC12/'Cargo.lock').read_text()
    s=once(s,'[[package]]\nname = "spire-engine"','[[package]]\nname = "combat_math_engine"\nversion = "0.1.0"\n\n[[package]]\nname = "spire-engine"')
    overlay('Cargo.lock',once(s,'name = "spire-engine"\nversion = "0.1.0"\ndependencies = [','name = "spire-engine"\nversion = "0.1.0"\ndependencies = [\n "combat_math_engine",').encode())
    return v
def pins():return {f.name:digest(f) for f in sorted(HOME.iterdir()) if f.is_file()}
def build(tag):
    verify()
    tree=inspect.getsource(b9.build)
    tree=once(tree,'env=dict(os.environ,','env=dict(os.environ,RUSTFLAGS="--cfg full -C target-cpu=native -A warnings",')
    tree=tree.replace("save(f'build/","save(f'unified/")
    ctx=dict(vars(b9),BASE=BUILD,SRC=SRC12,SIM9=BUILD/'rules',stage=stage,guard=guard,save=save,pins=pins)
    exec(tree,ctx)
    ctx['build'](tag)
if __name__=='__main__':
    build(sys.argv[1])
