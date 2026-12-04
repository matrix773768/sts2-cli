"""Build three offline benchmark drivers with the same compiler/profile, then rotate the test order."""
from build_meter import HERE,WORK,ROOT,OUT
from pathlib import Path
import shutil,subprocess,json,time,os,re
DIR=ROOT/"infra-fast-micro"
EXTERNAL=r'''
use sts2_core::{Character, Combat, CombatConfig};
use sts2_core::combat::Action;
type State=Combat;
fn start(seed:u32)->State{Combat::new(CombatConfig::new(Character::Ironclad,&format!("FAST{seed}"),0).unwrap())}
fn menu(s:&State)->usize{s.legal_actions().len()}
fn info(s:&State)->usize{s.state().player.hand.len()}
fn step(s:&mut State){s.apply(Action::EndTurn).unwrap();}
fn check(s:&State){assert!(s.legal_actions().contains(&Action::EndTurn));}
'''
MENTOR=r'''
use sts2_core::{Action,CombatState,GameVersion,runstate::RoomType,potions::CharacterId};
type State=CombatState;
fn start(seed:u32)->State{
    sts2_content::relics::dispatch::ensure_installed();
    sts2_core::relic_effects::ensure_installed();
    sts2_content::potions::dispatch::ensure_installed();
    let version=GameVersion::V0_111_0;
    let hash=version.run_seed_hash(&format!("FAST{seed}"));
    let mut rm=sts2_content::run_callbacks::new_run_manager_for_character_with_ascension(hash as i32,CharacterId::Ironclad,0).with_game_version(version).with_run_seed(hash);
    sts2_content::run_callbacks::enter_combat_for_encounter(&mut rm.run_state,"FUZZY_WURM_CRAWLER_WEAK",RoomType::Monster).unwrap()
}
fn menu(s:&State)->usize{sts2_core::legal_actions(s).len()}
fn info(s:&State)->usize{s.player.hand.len()}
fn step(s:&mut State){std::hint::black_box(sts2_core::apply(s,Action::EndTurn));}
fn check(s:&State){assert!(sts2_core::legal_actions(s).contains(&Action::EndTurn));}
'''
MAIN=r'''
use std::{hint::black_box,time::Instant};
fn main(){
    let mut sums=[0u128;6];let mut signature=0u64;
    for seed in 0..32{
        let mut state=start(seed);
        for _turn in 0..2{
            check(&state);signature=signature.wrapping_mul(131).wrapping_add((menu(&state)*16+info(&state)) as u64);
            let reps=512;
            let t=Instant::now();for _ in 0..reps{black_box(black_box(&state).clone());}sums[0]+=t.elapsed().as_nanos();
            let mut scratch=state.clone();let t=Instant::now();for _ in 0..reps{scratch.clone_from(black_box(&state));black_box(&scratch);}sums[1]+=t.elapsed().as_nanos();
            let t=Instant::now();for _ in 0..reps{black_box(menu(black_box(&state)));}sums[2]+=t.elapsed().as_nanos();
            let t=Instant::now();for _ in 0..reps{black_box(info(black_box(&state)));}sums[3]+=t.elapsed().as_nanos();
            let mut copies:Vec<_>=(0..reps).map(|_|state.clone()).collect();let t=Instant::now();for s in &mut copies{step(s);black_box(&*s);}sums[4]+=t.elapsed().as_nanos();
            step(&mut state);
        }
        let t=Instant::now();for _ in 0..128{let mut s=start(seed);step(&mut s);step(&mut s);black_box(s);}sums[5]+=t.elapsed().as_nanos();
    }
    println!("{{\"n\":32768,\"replays\":4096,\"ns\":{:?},\"signature\":{}}}",sums,signature);
}
'''
def build(k,extension="",tail=MAIN):
    src=ROOT/"infra-fast-spireborn" if k=="spireborn" else WORK/"infra3a-src/sts2-rs" if k=="mentor" else ROOT/"rep12a1-v1/simulation"
    crate=DIR/(k+extension);crate.mkdir(parents=True,exist_ok=True)
    (crate/"src").mkdir(exist_ok=True)
    manifest='[package]\nname="micro_'+k+extension+'"\nversion="0.1.0"\nedition="2021"\n[profile.release]\nopt-level=2\ncodegen-units=16\n[dependencies]\n'
    for dep in (["sts2-core"] if k=="spireborn" else ["sts2-core","sts2-content"]):
        manifest+=dep+'={path="'+(src/"crates"/dep).as_posix()+'"}\n'
    (crate/"Cargo.toml").write_text(manifest)
    (crate/"src/main.rs").write_text((EXTERNAL if k=="spireborn" else MENTOR)+tail)
    tools=WORK/"infra3a-tools";bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))),CARGO_TARGET_DIR=str(DIR/"target"))
    return subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--release","-j","3","--manifest-path",crate/"Cargo.toml"],env=env).returncode
def main():
    ks=["spireborn","mentor","project"];available=[k for k in ks if build(k)==0];rows=[]
    for rep in range(3):
        order=available[rep%len(available):]+available[:rep%len(available)]
        for k in order:
            start=time.time();exe=DIR/"target/release"/("micro_"+k+".exe");v=json.loads(subprocess.check_output([exe]))
            from host import job_cpu
            before=job_cpu();check=json.loads(subprocess.check_output([exe]));cpu=job_cpu()-before
            assert v["signature"]==check["signature"]
            rows.append(dict(engine=k,rep=rep,start=start,end=time.time(),cpu_second_process=cpu,**v))
        (OUT/"engine-micro.json").write_text(json.dumps(rows))
if __name__=="__main__":main()
