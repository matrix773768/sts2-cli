"""Instrument a private copy of the frozen native dispatcher; use its unchanged simulation library."""
from paths import *
import shutil
sys.path.insert(0,str(HERE.parent/"CombatValue"))
from build_search import compile_engine
from build import replace
def build():
    engine=BUILD/"engine"
    shutil.copytree(BASE/"engine",engine,dirs_exist_ok=True)
    p=engine/"Cargo.toml";p.write_text(replace(p.read_text(),'name="rep12a1_default"','name="rep12c"'))
    p=engine/"src/bin/collect.rs";s=p.read_text()
    if (HERE/"probe.rs").exists():
        public=engine/"src/public.rs"
        public.write_text(replace(public.read_text(),"pub(crate) fn card(s:","pub fn card(s:"))
        s += "\n"+(HERE/"probe.rs").read_text()
        s=replace(s,'let (choices,reference)=if open{','let mut packets=Vec::new();let (choices,reference)=if open{')
        s=replace(s,'let out=open_plan(&d,a,f,r,net,&ranked,salt,32);','reset_projections();PROBE_ON.with(|x|x.set(job["probe"]==true));let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize); PROBE_ON.with(|x|x.set(false));')
        s=replace(s,'(out.choices,out.reference)','packets=out.approx_packets;(out.choices,out.reference)')
        s=replace(s,'struct OpenMenu {','struct OpenMenu {\n    approx_packets:Vec<Value>,')
        anchor='exact.push(state);out.choices.push(json!({"actions":actions,"end":value,"rank":node.rank,"reference":reference}));'
        s=replace(s,anchor,'''if PROBE_ON.with(|x|x.get()) {out.approx_packets.push(state.as_ref().map(probe_packet).unwrap_or(Value::Null));}
            '''+anchor)
        s=replace(s,'"c_menu":choices,"deck":v.run.deck,"score_only":!reference','"c_menu":choices,"approx_packets":packets,"deck":v.run.deck,"score_only":!reference || choices.len()<2')
        # Evaluate singleton menus for coverage; original deployment still acts only on comparable menus.
        s=replace(s,'if choices.len()>=2{','if choices.len()>=2 || (job["probe"]==true && choices.len()==1){')
        s=replace(s,'if reference {queued=choices[chosen]', 'if reference && choices.len()>=2 {queued=choices[chosen]')
        s=replace(s,'if job["hidden_test"]==true {','''if let Some(mode)=job["private_challenge"].as_str(){
            let mut env=d.environment().clone();let v=frame.view();
            let swap=v.combat.unwrap().bag.len()>=2;
            spire_engine::rep3_witness::hidden(&mut env,mode=="order" && swap,mode=="rng");
            d=Driver::from_environment(env);frame=d.observe();
        }
        if job["hidden_test"]==true {''')
        # Historical physical prefixes only. Score a detached, freshly blinded copy of the realized C.
        s=replace(s,'if marker == -12 { BOUNDARIES', '''if marker == -12 && HIST_ENABLED.with(|x|x.get()){
            reset_projections();let mut shell=s.clone();
            shell.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(shell.game_version,0);
            sts2_core::blindfold::belief_root(&mut shell,129);
            HIST_PACKETS.with(|v|v.borrow_mut().push(probe_packet(&shell)));
        }
        if marker == -12 { BOUNDARIES''')
        s=replace(s,'let mut first=true;', 'HIST_ENABLED.with(|v|v.set(job["history_probe"]==true));let mut first=true;')
        s=replace(s,'"rows":detailed,"search_log":menu_log','"rows":detailed,"history_probes":HIST_PACKETS.with(|v|std::mem::take(&mut *v.borrow_mut())),"search_log":menu_log')
        p.write_text(s)
    if "--source-only" not in sys.argv:
        compile_engine(BUILD,"rep12c")
if __name__=="__main__":
    if "--after-warm" in sys.argv:
        while not (LOG/"queue/warm-build.done").exists(): time.sleep(1)
    build()

