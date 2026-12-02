"""Time an isolated copy of the deployed collector, including allocator traffic."""
import os,shutil,subprocess
from settings import *
from native import edit

def main():
    engine=BUILD/"engine";shutil.copytree(EVENT_BUILD/"engine",engine,dirs_exist_ok=True)
    src=engine/"src";lib=src/"lib.rs";lib.write_text(lib.read_text(encoding="utf8")+"\npub mod p0;\n",encoding="utf8")
    (src/"p0.rs").write_text((HERE/"timers.rs").read_text(encoding="utf8"),encoding="utf8")
    p=src/"bin/collect.rs";frame=src/"entity_input/frame.rs"
    edit(src/"bin/rep4a1.rs","        CALLS.fetch_add(1, Relaxed);","        spire_engine::p0::allocated(l.size()); CALLS.fetch_add(1, Relaxed);")
    def repl(path,a,b):edit(path,a,b)
    def expr(path,expression,idx,libname="spire_engine"):
        repl(path,expression,libname+"::p0::timed("+str(idx)+",||"+expression+")")
    expr(frame,"r.get_available_actions()",4,"crate")
    expr(frame,"self.env.apply_public_action(a, before.combat.as_ref())",5,"crate")
    repl(frame,"pub fn observe(&mut self) -> Frame {","pub fn observe(&mut self) -> Frame { let _p=crate::p0::Guard::new(3);")
    repl(p,"let mut d = Driver::new(seed);","spire_engine::p0::take();let mut d=spire_engine::p0::timed(0,||Driver::new(seed));")
    expr(p,'d.step(&frame, local).expect("natural prefix replay")',1)
    repl(p,"let replay_us = replay_clock.elapsed().as_micros() as u64;","let replay_us = replay_clock.elapsed().as_micros() as u64;let prefix_stats=spire_engine::p0::take();")
    # The hidden-test diagnostic contains a second encode; only replace the main combat loop.
    repl(p,"let s = enc.encode(v, a);\n            let mut filtered;","let s=spire_engine::p0::timed(6,||enc.encode(v,a));let prep_clock=spire_engine::p0::Guard::new(7);\n            let mut filtered;")
    repl(p,"let other=outside_policy.as_ref().filter(|_|!combat);","drop(prep_clock);let actor_clock=spire_engine::p0::Guard::new(8);let other=outside_policy.as_ref().filter(|_|!combat);")
    repl(p,'if job["audit_menu"]==true {menus.push','drop(actor_clock);if job["audit_menu"]==true {menus.push')
    repl(p,'let full_menu:Vec<_>=v.menu.iter().map(|m|format!("{m:?}")).collect();','let full_menu:Vec<_>=spire_engine::p0::timed(9,||v.menu.iter().map(|m|format!("{m:?}")).collect());')
    expr(p,"serde_json::to_vec(&(v.combat,&v.run.deck,&full_menu)).unwrap()",10)
    expr(p,'format!("{:016x}",bytes.iter().fold(14695981039346656037u64,|h,b|(h^*b as u64).wrapping_mul(1099511628211)))',11)
    repl(p,'let menu:Vec<_>=p.actions.iter()', 'let _detail=spire_engine::p0::Guard::new(12);let menu:Vec<_>=p.actions.iter()')
    repl(p,"fn boundary(s:&sts2_core::CombatState,draw:i32,side_fired:bool) {","fn boundary(s:&sts2_core::CombatState,draw:i32,side_fired:bool) {let _c=spire_engine::p0::Guard::new(13);")
    repl(p,"if !tr::armed(){return}","if !tr::armed(){return}let _e=spire_engine::p0::Guard::new(14);")
    expr(p,"d.step(&frame,local);".rstrip(";"),2)
    repl(p,'let native=p.actions[idx][2] as usize;', 'let binding_clock=spire_engine::p0::Guard::new(15);let native=p.actions[idx][2] as usize;')
    repl(p,'if harvest && assisted {Environment::diagnostic_hp_floor(-1);}', 'drop(binding_clock);if harvest && assisted {Environment::diagnostic_hp_floor(-1);}')
    repl(p,'if fight_end { break if fight_won { "BattleVictory" } else { "Death" }.into(); }','''if fight_end { break if fight_won { "BattleVictory" } else { "Death" }.into(); }
            if job["stop_c"]==true && boundaries.last().is_some_and(|b|b[1]["draw"].as_i64().unwrap()>=0){break "BoundaryC".into();}''')
    repl(p,'report.push(row);','row["p0"]=json!(spire_engine::p0::take());row["prefix_p0"]=json!(prefix_stats);report.push(row);')
    repl(p,'save(&work.join("episodes.json"), &json!(report))','''spire_engine::p0::take();
    let val=spire_engine::p0::timed(16,||json!(report));
    let bytes=spire_engine::p0::timed(17,||serde_json::to_vec_pretty(&val).unwrap());
    spire_engine::p0::timed(18,||fs::write(work.join("episodes.json"),bytes).unwrap());
    save(&work.join("p0-output.json"),&json!(spire_engine::p0::take()))''')
    infra=REPO.parent/"infra3a-tools";bindir=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bindir.parent.rglob("*gcc.exe"))))
    subprocess.run([bindir/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":main()
