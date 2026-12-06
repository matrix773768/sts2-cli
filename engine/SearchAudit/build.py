"""Add diagnostics and conditional execution to a copy of the validated FAST-1 source."""
import os
from pathlib import Path
import shutil
import subprocess

from search_study import ASSET, BUILD, FAST, HERE, OUT, REPO, open_pin, pin, read, save, sha


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Non-unique frozen anchor: {old}")
    return text.replace(old, new)


def patch(source):
    source = '''thread_local! {
    static AUDIT_ROOTS: std::cell::RefCell<(u32, std::collections::BTreeMap<usize, Driver>)> =
        Default::default();
}
''' + source
    old = '        let mut d = fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone());'
    source = change(source, old, '''        let audit_at = job["audit_snapshot"].as_u64().map(|i|i as usize);
        let audit_capture = job["audit_capture"] == true;
        let sampled = job["paired_sample"].as_u64();
        let forced = job["audit_force"].as_array();
        let force_len = forced.map_or(0, Vec::len);
        if audit_capture {
            AUDIT_ROOTS.with(|slot| *slot.borrow_mut() = (seed, Default::default()));
        }
        let mut d = if let Some(step) = audit_at {
            assert!(fork.is_none() && !audit_capture && job["task"] == "C");
            AUDIT_ROOTS.with(|slot| {
                let roots = slot.borrow();
                assert_eq!(roots.0,seed);
                roots.1.get(&step).expect("physical snapshot").clone()
            })
        } else { fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone()) };''')
    source = change(source, 'if let Some(prefix) = job["prefix"].as_array() {',
                    'if let Some(prefix) = job["prefix"].as_array().filter(|_|audit_at.is_none()) {')
    mark = '        if let Some(variant)=job["practice_build"].as_u64(){'
    # Same sampling law as REP-12G. The independent verifier uses the historical binary.
    source = change(source, mark, '''        if let Some(key) = sampled {
            assert!(practice && job["eval"]==true && !assisted);
            let public = frame.view().combat.cloned();
            let legal = frame.view().menu.to_vec();
            let mask = frame.view().masked;
            let mut physical = d.environment().clone();
            if let Some(prior)=job["paired_scramble_first"].as_u64() {
                physical=physical.paired_world(prior);
            }
            d=Driver::from_environment(physical.paired_world(key));
            frame=d.observe();
            assert_eq!(public.as_ref(),frame.view().combat,"conditional public board");
            assert_eq!(legal,frame.view().menu,"conditional legal bindings");
            assert_eq!(mask,frame.view().masked,"conditional legal mask");
        }
        let root_public = if job["audit_root_public"]==true {
            json!({"board":frame.view().combat,"menu":frame.view().menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),
                "masked":frame.view().masked,"deck":frame.view().run.deck})
        } else {Value::Null};
''' + mark)
    source = change(source, 'if job["search"]==true && combat && queued.is_empty(){',
                    'if job["search"]==true && combat && queued.is_empty() && steps>=force_len {')
    source = change(source, '            log["has_reference"]=json!(reference);', '''            log["has_reference"]=json!(reference);
            if job["audit_log"]!=false {
                log["actor"]=json!(baseline);
                log["pending_root"]=json!(b.choice.is_some());
                log["baseline_binding"]=json!(audit_binding(v,baseline));
                if audit_capture {
                    AUDIT_ROOTS.with(|slot| {slot.borrow_mut().1.insert(steps,d.clone());});
                }
            }''')
    source = change(source, '        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else(||{assert!(job["eval"]==true && job["open"]==true);idx});', '''
        if let Some(tape)=forced.filter(|_|steps<force_len) {
            native=tape[steps].as_u64().unwrap() as usize;
            if native>=v.menu.len() || v.masked==Some(native) {
                break "ConditionalIllegalAction".into();
            }
        }
        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else(||{assert!(job["eval"]==true && job["open"]==true);idx});''')
    source = change(source, '                    assert!(ended);assert_eq!(expected,json!({"hp":if death{0}else{hp(v)},"terminal":true}));', '''
                    let actual=json!({"hp":if death{0}else{hp(v)},"terminal":true});
                    if sampled.is_some() && (!ended || expected!=actual) {break "ConditionalPlanTerminalMismatch".into();}
                    assert!(ended);assert_eq!(expected,actual);''')
    source = change(source, '                    assert_eq!(&expected,&last.filter(|v|v[0]==steps-1).expect("planned C missing")[1]);', '''
                    let reached=last.filter(|v|v[0]==steps-1).map(|v|&v[1]);
                    if sampled.is_some() && reached!=Some(&expected) {break "ConditionalPlanCMismatch".into();}
                    assert_eq!(&expected,reached.expect("planned C missing"));''')
    source = change(source, '"reached":bosses.contains(&1),"steps":steps,', '"reached":bosses.contains(&1),"steps":steps,"audit_root_public":root_public,"restore_us":replay_us,')
    source = change(source, '    uncertain:usize, duplicates:usize, legal:usize, admitted:usize, terminal:usize, known_draws:usize,',
                    '''    uncertain:usize, duplicates:usize, legal:usize, admitted:usize, terminal:usize, known_draws:usize,
    stops:std::collections::BTreeMap<&'static str,usize>, reference_stop:&'static str,
    pending_visits:usize, frontier_pending:usize,''')
    source = change(source, '"terminal":self.terminal,"known_draws":self.known_draws,"has_reference":self.reference})',
                    '''"terminal":self.terminal,"known_draws":self.known_draws,"has_reference":self.reference,
        "stops":self.stops,"reference_stop":self.reference_stop,
        "pending_visits":self.pending_visits,"frontier_pending":self.frontier_pending})''')
    source = change(source, 'fn open_plan(root:&Driver', '''fn audit_binding(v:View,n:usize)->Value{
    let action=v.menu[n];
    let (kind, card)=match action {
        PlayCard{hand_idx,..}=>("card",Some(v.combat.unwrap().hand[hand_idx].kind.as_str())),
        DrinkPotion{..}=>("potion",None),
        EndTurn=>("end_turn",None),
        _=>("other",None),
    };
    json!({"kind":kind,"card":card,"action":format!("{action:?}")})
}
fn open_plan(root:&Driver''')
    source = change(source, '        let mut state=None;let mut end=None;', '        let mut state=None;let mut end=None;let stop;')
    source = change(source, 'else{out.invalid+=1;break};\n            actions.push(next);',
                    'else{out.invalid+=1;stop="illegal";break};\n            out.pending_visits+=usize::from(before.view().combat.is_some_and(|b|b.choice.is_some()));\n            let binding=audit_binding(before.view(),next);\n            actions.push(next);')
    source = change(source, 'sts2_core::OpenSettled>(){end=Some(json!({"terminal":true,"hp":hp.0}));}',
                    'sts2_core::OpenSettled>(){end=Some(json!({"terminal":true,"hp":hp.0}));stop="terminal";}')
    source = change(source, 'out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,"reference":reference}));',
                    '''stop=if reason=="rep12-draw"{"unknown_draw"}else{"mechanism_rng"};out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,"reference":reference,"event":stop,"binding":binding}));''')
    source = change(source, 'state=Some(s);},\n                        _=>{out.invalid+=1;out.prefixes.push(json!({"exception_path":actions}));}',
                    'state=Some(s);stop="C";},\n                        _=>{out.invalid+=1;stop="exception";out.prefixes.push(json!({"exception_path":actions}));}')
    source = change(source, 'Ok(Err(_))=>{out.invalid+=1;break}','Ok(Err(_))=>{out.invalid+=1;stop="native_error";break}')
    source = change(source, 'else{hp(after.view())}}));break','else{hp(after.view())}}));stop="terminal";break')
    source = change(source, 'if out.transitions>=limit{out.budget+=1;break}', '''if out.transitions>=limit{
                        out.budget+=1;
                        let pending=after.view().combat.is_some_and(|b|b.choice.is_some());
                        out.frontier_pending+=usize::from(pending);
                        stop=if pending{"budget_pending"}else{"budget"};break
                    }''')
    source = change(source, 'if order.is_empty(){out.invalid+=1;break}','if order.is_empty(){out.invalid+=1;stop="no_legal";break}')
    source = change(source, '        if let Some(value)=end{\n            if reference{out.reference=true}',
                    '        *out.stops.entry(stop).or_insert(0)+=1;\n        if reference {out.reference_stop=stop;}\n        if let Some(value)=end{\n            if reference{out.reference=true}')
    return change(source, '    out.budget+=queue.len();', '''    out.frontier_pending+=queue.iter().filter(|n|n.parent.1.view().combat.is_some_and(|b|b.choice.is_some())).count();
    out.budget+=queue.len();''')


def build():
    base = read(FAST / "build-compact.json")["O64"]
    open_pin(dict(path=base["binary"], sha256=base["sha256"]))
    original = ASSET / "engine-builds/infra-fast-1/first/compact-source/rep12f-v1"
    for path, digest in base["modified"].items():
        assert sha(original / path) == digest, path
    work = BUILD / "source"
    if not work.exists():
        shutil.copytree(original, work)
    collector = "src/bin/collect.rs"
    environment = "src/environment.rs"
    (work / collector).write_bytes(patch((original / collector).read_text("utf8")).encode())
    old = "    pub fn search_copy(&self,seed:u64)->Self{"
    method = '''    pub fn paired_world(&self, seed: u64) -> Self {
        let mut copy = self.clone();
        let combat = copy.rm.combat.as_mut().expect("paired combat root");
        assert!(!combat.player.deferred_draw_order && combat.allies.is_empty());
        combat.run_rng = sts2_core::run_rng_set::RunRngSet::new_for(combat.game_version, seed);
        sts2_core::blindfold::blindfold_root(combat, seed);
        copy
    }

'''
    (work / environment).write_bytes(change((original / environment).read_text("utf8"), old, method+old).encode())
    tools = REPO.parent / "infra3a-tools"
    bins = next((tools / "build-rustup/toolchains").glob("*/bin"))
    target = BUILD / "target"
    env = dict(os.environ, PATH=str(bins)+os.pathsep+os.environ["PATH"],
               CARGO_TARGET_DIR=str(target), CARGO_HOME=str(tools / "build-cargo"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins / "cargo.exe", "--config", tools / "local.toml", "build", "--offline",
                    "--locked", "--release", "-j", "12", "--features", "rep3-probe",
                    "--bin", "rep12f", "--manifest-path", work / "Cargo.toml"], env=env, check=True)
    save(OUT / "build.json", dict(binary=pin(target / "release/rep12f.exe"), baseline=base,
                                patched={k:pin(work / k) for k in (collector, environment)},
                                attachment=sha(Path(__file__))))


if __name__ == "__main__":
    build()
