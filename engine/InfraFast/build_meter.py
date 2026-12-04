"""Make isolated, observation-only Cargo builds. No production sources or executables are overwritten."""
from host import HERE,REPO,OUT
import shutil,os,subprocess,sys,json
from pathlib import Path
WORK=REPO.parent
ROOT=WORK/"sts2-assets/engine-builds"
DEST=ROOT/"infra-fast-meter-v1"
TYPES=["map","legal","mechanism","frame","board","encoding","actor_forward","graph","copy_sites","probe_other","actor_scoring_other","native_load","python_wait","native_write","all_native_other","init_run","boundary_project","probe_start","actor_prepare","rpc_render_write","forecast","preview"]
def modify(path,fn):
    s=path.read_text(encoding="utf8");path.write_text(fn(s),encoding="utf8")
def scope(path, sig, tag, core=False):
    def edit(s):
        a=s.index(sig);i=s.index("{",a)+1
        return s[:i]+"let _infra_scope="+("crate" if core else "sts2_core")+"::fast_meter::enter("+str(TYPES.index(tag))+");"+s[i:]
    modify(path,edit)
def replace_sites(path, old, tag):
    def edit(s):return s.replace(old,"sts2_core::fast_meter::measured("+str(TYPES.index(tag))+",||"+old+")")
    modify(path,edit)
def build():
    sim=DEST/"simulation";original=ROOT/"rep12a1-v1/simulation"
    shutil.copytree(original,sim,dirs_exist_ok=True)
    core=sim/"crates/sts2-core/src"
    shutil.copyfile(HERE/"meter.rs",core/"fast_meter.rs")
    modify(core/"lib.rs",lambda s:s+"\npub mod fast_meter;\n")
    for file,method,tag in [("runstate.rs","fn generate_map(&mut","map"),("run_manager.rs","fn get_available_actions(&self","legal"),("run_manager.rs","fn take_action(&mut","mechanism"),("lib.rs","fn apply(state: &mut CombatState","mechanism"),("lib.rs","fn legal_actions(state:","legal"),("combat_loop.rs","fn start_player_turn(","probe_start")]:
        scope(core/file,method,tag,True)
    tools=WORK/"infra3a-tools";bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_TARGET_DIR=str(DEST/"target"),CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    for mode,tag,exe in [("probe","rep12c-v1","rep12c"),("combo","rep12b-cached-v1","rep12b")]:
        eng=DEST/mode
        shutil.copytree(ROOT/tag/"engine",eng,dirs_exist_ok=True)
        modify(eng/"Cargo.toml",lambda s:s.replace(original.as_posix(),sim.as_posix()))
        src=eng/"src";body=src/"bin/collect.rs"
        for file,sig,t in [("entity_input/frame.rs","fn observe(&mut self) -> Frame","frame"),("public.rs","fn board(s:","board"),("public.rs","fn boundary_board(","boundary_project"),("entity_input/encode.rs","fn encode<'a>(","encoding"),("capacity/model.rs","fn run_phase(","actor_forward"),("bin/rep4a1.rs","fn graph(&self","graph"),("environment.rs","fn new(seed:","init_run"),("bin/collect.rs","fn open_scores(","actor_scoring_other")]:
            scope(src/file,sig,t)
        if mode=="probe":scope(body,"fn probe_packet(","probe_other")
        scope(src/"entity_network/prepare.rs","fn prepare(s:","actor_prepare")
        modify(body,lambda s:'macro_rules! fast_print {($($arg:tt)*)=>{{let _timer=sts2_core::fast_meter::enter(19);println!($($arg)*);}};}\n'+s.replace('println!("{}",json!', 'fast_print!("{}",json!'))
        replace_sites(body,'fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap())',"native_write")
        for expr,tag2 in [("battle_local::forecast(&local,&mut p,v)","forecast"),("preview::add(&mut p,v)","preview")]:
            replace_sites(body,expr,tag2)
        if mode=="probe":
            for expr in ["let mut start=c.clone();","let mut clone=s.clone();","let mut one=ready.clone();"]:
                modify(body,lambda s,e=expr:s.replace(e,e.split("=")[0]+"=sts2_core::fast_meter::measured(8,||"+e.split("=")[1][:-1]+");"))
        for expr in ["(*node.parent).clone()","(*branch).clone()","basis.clone()","pre.clone()","ready.clone()","let mut start=c.clone();","let mut clone=s.clone();"]:
            if expr.startswith("let"):continue
            replace_sites(body,expr,"copy_sites")
        replace_sites(body,"std::io::stdin().read_line(&mut line)","python_wait")
        for term in ["Assets::load()","Rules::load()","Features::frozen(&a)","Net::load(work, &f, &r)"]:
            replace_sites(src/"bin/rep4a1.rs",term,"native_load")
        main=src/"bin/rep4a1.rs"
        modify(main,lambda s:s.replace("fn main() {","fn main(){ {let _g=sts2_core::fast_meter::enter(14); fast_main();} sts2_core::fast_meter::save(); }\nfn fast_main() {"))
        subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--release","-j","4","--features","rep3-probe","--bin",exe,"--manifest-path",eng/"Cargo.toml"],env=env,check=True)
    (OUT/"meter-labels.json").write_text(json.dumps(TYPES))
if __name__=="__main__":build()
