"""Build REP-12D's probe as a separate frozen-open derivative."""
from common import *
import shutil
BASE=ASSET/"engine-builds/rep12c-v1"
CORE=ASSET/"engine-builds/rep12a1-v1/simulation"
DEST=ASSET/"engine-builds/rep12d-probe-v1"
def replace(s,a,b):
    assert a in s,a
    return s.replace(a,b)
def build_probe():
    e=DEST/"engine";sim=DEST/"simulation"
    shutil.copytree(BASE/"engine",e,dirs_exist_ok=True);shutil.copytree(CORE,sim,dirs_exist_ok=True)
    p=e/"Cargo.toml";p.write_text(replace(replace(p.read_text(),CORE.as_posix(),sim.as_posix()),'name="rep12c"','name="rep12d_probe"'))
    p=sim/"crates/sts2-core/src/run_manager.rs";s=p.read_text()
    s=replace(s,"    fn exit_combat_and_transition(&mut self) -> ActionResult {",'''    pub fn counterfactual_settlement(&mut self,combat: CombatState) {
        assert!(combat.player_won && combat.is_over);
        if self.run_state.event_combat.is_some(){std::panic::resume_unwind(Box::new("approx_event_settlement"));}
        self.run_state.rng=crate::run_rng_set::RunRngSet::new_for(combat.game_version,0);
        self.combat=Some(combat);
        let _=self.exit_combat_and_offer_rewards();
    }
    fn exit_combat_and_transition(&mut self) -> ActionResult {''')
    p.write_text(s)
    p=e/"src/environment.rs";p.write_text(p.read_text()+'''
impl Environment {
    pub fn counterfactual_settlement(&self,combat:&sts2_core::CombatState)->Option<i32>{
        if !combat.player_won{return Some(0);}
        let mut run=self.rm.clone();
        let open=sts2_core::REP12_OPEN.with(|f|f.replace(true));
        let spec=sts2_core::REP12_SPECULATIVE.with(|f|f.replace(true));
        let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||run.counterfactual_settlement(combat.clone())));
        sts2_core::REP12_OPEN.with(|f|f.set(open));sts2_core::REP12_SPECULATIVE.with(|f|f.set(spec));
        result.err().and_then(|e|e.downcast_ref::<sts2_core::OpenSettled>().map(|x|x.0))
    }
}
''')
    p=e/"src/bin/collect.rs";s=p.read_text()
    s=replace(s,'map(probe_packet)','map(|c|probe_packet(c,Some(root.environment())))')
    s=replace(s,'push(probe_packet(&shell))','push(probe_packet(&shell,None))')
    s=replace(s,'fn probe_packet(c:&CombatState)->Value','fn probe_packet(c:&CombatState,world:Option<&spire_engine::environment::Environment>)->Value')
    s=replace(s,"fn approx_terminal(s:&CombatState)->Value {\n    // Core-only settlement precedes run-manager victory healing.\n    json!({\"terminal\":true,\"hp\":if s.player_won {s.player.current_hp.max(0)}else{0}})\n}",
    '''fn approx_terminal(s:&CombatState,world:Option<&spire_engine::environment::Environment>)->(Value,&'static str){
        match if !s.player_won{Some(0)}else{world.and_then(|w|w.counterfactual_settlement(s))}{
            Some(hp)=>(json!({"terminal":true,"hp":hp,"core_hp":s.player.current_hp}),"native_run_settlement"),
            None=>(Value::Null,"unknown_run_settlement"),
        }
    }''')
    s=replace(s,'fn settle(s:&CombatState,base:&Value,transitions:&mut usize)','fn settle(s:&CombatState,base:&Value,transitions:&mut usize,world:Option<&spire_engine::environment::Environment>)')
    s=replace(s,'(approx_terminal(s),"core_terminal")','approx_terminal(s,world)')
    s=replace(s,'(approx_terminal(&clone),"core_terminal")','approx_terminal(&clone,world)')
    s=replace(s,'&base,&mut transitions)','&base,&mut transitions,world)')
    s=replace(s,'groups.sort_by_key(|(k,g)|std::cmp::Reverse((g.known,k.damage.max(k.block),g.middle+g.discard)));','''
        let odds=|g:&Group| {
            let miss=|n:usize,k:usize,t:usize| (0..t).fold(1.0,|p,i|p*(n-k).saturating_sub(i) as f64/(n-i) as f64);
            if g.known {1.0} else {1.0-miss(middle,g.middle,take_middle)*miss(discard,g.discard,take_discard)}
        };
        groups.sort_by(|(ka,a),(kb,b)|odds(b).total_cmp(&odds(a)).then_with(||ka.cmp(kb)));
''')
    s=replace(s,'for (k,g) in groups.into_iter().take(4) {','''for (rank,(k,g)) in groups.into_iter().enumerate() {
        if rank>=6 {entries.push(json!({"card":k.kind,"level":k.level,"known":g.known,"middle":g.middle,"discard":g.discard,"legal":null,"outcomes":[]}));continue;}
''')
    a=s.index('    // Interleave targets across cards');b=s.index('            attempts+=1;transitions+=1;',a)
    s=s[:a]+'''    let mut schedule=Vec::new();
    // First cover each selected type, then complete currently available target sets
    // where possible. Never use hidden identity to break a schedule tie.
    for (i,(_,actions)) in prepared_cards.iter().enumerate(){if !actions.is_empty(){schedule.push((i,0));}}
    let mut completion:Vec<_>=(0..prepared_cards.len()).collect();
    completion.sort_by_key(|&i|(prepared_cards[i].1.len(),i));
    for i in completion {for k in 1..prepared_cards[i].1.len(){schedule.push((i,k));}}
    for (i,k) in schedule.into_iter().take(12){
            let (basis,acts)=&prepared_cards[i];let action=&acts[k];
'''+s[b:]
    s=replace(s,'push(json!([target,method,delta]));\n        }\n    }','push(json!([target,method,delta]));\n    }')
    p.write_text(s)
    tools=REPO.parent/"infra3a-tools";bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_DIR=str(DEST/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--release","-j","6","--features","rep3-probe","--bin","rep12d_probe","--manifest-path",e/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build_probe()
