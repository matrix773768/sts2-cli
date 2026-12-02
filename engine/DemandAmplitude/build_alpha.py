"""Interpolate final candidate logits; alpha=1 preserves the exact original f32 addition."""
import subprocess
from amplitude import *
from native_build import replace

def build():
    engine=BUILD/"engine";shutil.copytree(BASE.parents[2]/"engine",engine,dirs_exist_ok=True)
    model=engine/"src/capacity/model.rs"
    replace(model,"pub fn load_demand(path:",'''thread_local! {
        static ALPHA: std::cell::Cell<f32> = const { std::cell::Cell::new(1.) };
        static REF_GATE: std::cell::RefCell<Option<Vec<f32>>> = const { std::cell::RefCell::new(None) };
    }
    pub fn set_alpha(a:f32){assert!(a.is_finite() && a>=0.);ALPHA.with(|v|v.set(a));}
    pub fn load_demand(path:''')
    replace(model,"    set_demand(None);",'''    set_demand(Some([0.,0.]));
    GATE.with(|g| REF_GATE.with(|r|*r.borrow_mut()=g.borrow().clone()));
    set_demand(None);''')
    replace(model,"fn demand_score(q:&[f32;64])->Option<f32>{\n    GATE.with",'''fn demand_score(q:&[f32;64],reference:bool)->Option<f32>{
    (if reference {&REF_GATE} else {&GATE}).with''')
    replace(model,'if let Some(delta)=demand_score(&q){*logits.last_mut().unwrap()+=delta;}', '''if let Some(delta)=demand_score(&q,false){
        let last=logits.last_mut().unwrap();
        let requested=*last+delta;
        let a=ALPHA.with(|v|v.get());
        *last=if a==1.{requested}else{
            let reference=*last+demand_score(&q,true).unwrap();
            if a==0.{reference}else{reference+a*(requested-reference)}
        };
    }''')
    replace(engine/"src/bin/collect.rs",'        let head_path=work.join("demand.json");','''        spire_engine::capacity::model::set_alpha(job["alpha"].as_f64().unwrap_or(1.) as f32);
        let head_path=work.join("demand.json");''')
    infra=REPO.parent/"infra3a-tools";bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(BUILD/"target"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
