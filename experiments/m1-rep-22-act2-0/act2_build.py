"""Patch the pinned research collector while keeping the Act I wire contract."""
import shutil
import sys

from act2_entry import HERE, OUT, OV, REPO, open_pin, pin, read, save
from build21 import change, compile_native


def edit(text):
    text += '\n#[path="act2_evidence.rs"] mod act2_evidence;\n'
    text = change(text, '    if jobs[0]["future_replay"]==true', '''    if jobs[0]["act2_replay"].is_array() {
        let result: Vec<_> = jobs.as_array().unwrap().iter().map(|job|
            act2_evidence::replay(job["seed"].as_u64().unwrap() as u32,
                                  job["act2_replay"].as_array().unwrap())).collect();
        fs::write(work.join("episodes.json"), serde_json::to_vec(&result).unwrap()).unwrap();
        return;
    }
    if jobs[0]["future_replay"]==true''')
    text = change(text, '        let mut ov_fights = Vec::new();', '''        let mut ov_fights = Vec::new();
        let through_act2 = task=="A" && job["act2_run"]==true;
        let chance_act2 = through_act2 && job["act2_chance"]==true;
        let mut act2 = act2_evidence::Milestones::default();''')
    text = change(text, 'if job["ov_control"]==true && ov_decision',
                  'if job["ov_control"]==true && (!through_act2 || v.run.act==1) && ov_decision')
    text = change(text, '&& ordinary && v.run.act==1;', '&& ordinary && (v.run.act==1 || (chance_act2 && v.run.act==2));')
    text = change(text, 'job["chance_full"]==true && v.run.act==1',
                  'job["chance_full"]==true && (v.run.act==1 || (chance_act2 && v.run.act==2))')
    text = change(text, 'assert!(public.run.act == 1 && public.combat.is_some());',
                  'assert!((public.run.act == 1 || (public.run.act == 2 && job["act2_chance"]==true)) && public.combat.is_some());')
    text = change(text, '            frame = next; if measured', '''            if through_act2 && (won_stage != 0 || next.view().run.act==2) {
                act2.record(&d, &next, steps, won_stage);
            }
            frame = next; if measured''')
    text = change(text, '            if won_stage==1 {break "Boss1Clear".into();}', '''            if won_stage==1 && !through_act2 {break "Boss1Clear".into();}
            if won_stage==2 && through_act2 {break "Boss2Clear".into();}''')
    return change(text, '        let episode=report.last_mut().unwrap();', '''        let episode=report.last_mut().unwrap();
        if through_act2 {
            episode["act2_milestones"] = act2.value();
            episode["act2_attempted_action"] = episode["tape"].as_array().and_then(|t|t.get(steps)).cloned().unwrap_or(Value::Null);
        }''')


def sphere_environment(text):
    begin='''        if self.rm.phase() == Phase::Event
            && self.rm.run_state.current_event == Some(sts2_core::events::EventId::CrystalSphere)
            && matches!(action, RunAction::EventChoice { .. })
        {
            return Err(Outcome::Unresolved("CrystalSphereDigMenu".into()));
        }'''
    text=change(text,begin,'''        let sphere = self.act2_sphere() && matches!(action, RunAction::EventChoice { .. });
        if !sphere && self.rm.phase() == Phase::Event
            && self.rm.run_state.current_event == Some(sts2_core::events::EventId::CrystalSphere)
            && matches!(action, RunAction::EventChoice { .. })
        {
            return Err(Outcome::Unresolved("CrystalSphereDigMenu".into()));
        }''')
    text=change(text,'        match self.rm.take_action(action) {','''        let digger = self.rm.run_state.crystal_sphere_digger;
        if sphere { self.rm.run_state.crystal_sphere_digger = false; }
        let result = self.rm.take_action(action);
        if sphere { self.rm.run_state.crystal_sphere_digger = digger; }
        match result {''')
    return change(text,'    pub fn roster_identity(','''    pub fn act2_sphere(&self) -> bool {
        self.rm.run_state.act_index == 2 && self.rm.phase() == Phase::Event
            && self.rm.run_state.current_event == Some(sts2_core::events::EventId::CrystalSphere)
    }

    pub fn roster_identity(''')


def standard_query(text):
    text=change(text, '    if q["terminal"]==true {', '''    let requested_act = if q["act2_standard"]==true {2} else {1};
    if q["terminal"]==true {
        if requested_act != 1 { return Err("act2_terminal_context_unsupported"); }''')
    text=change(text, '|| rs.act_index!=1 ||', '|| rs.act_index!=requested_act ||')
    text=change(text,'    let enc=act1_encounters(rs.act1).iter().find(|e|e.id==enc_id).ok_or("outside_region_pool")?;',
        '''    let catalog = if requested_act == 2 {
        sts2_content::encounters::act2_hive::ACT2_ENCOUNTERS
    } else {act1_encounters(rs.act1)};
    let enc=catalog.iter().find(|e|e.id==enc_id).ok_or("outside_region_pool")?;''')
    text=change(text,'    let gen=rs.generated_rooms.first_mut().ok_or("missing_act_context")?;',
        '''    let act_index = usize::from(requested_act)-1;
    let weak_limit = if requested_act==2 {u32::from(sts2_core::acts::act_2().num_weak_encounters)} else {3};
    let gen=rs.generated_rooms.get_mut(act_index).ok_or("missing_act_context")?;''')
    text=change(text,'rs.monster_combats_this_act<3','rs.monster_combats_this_act<weak_limit')
    text=change(text,'    let combat=builder(rs,1,room).ok_or("unsupported_native_initializer")?;',
        '    let combat=builder(rs,requested_act,room).ok_or("unsupported_native_initializer")?;')
    return change(text,'    rs.generated_rooms[0]=generated;', '    rs.generated_rooms[act_index]=generated;')


def complete_collector(text):
    text=change(text,'let chance_act2 = through_act2 && job["act2_chance"]==true;',
        '''let chance_act2 = (through_act2 || outer_battle && job["outer_query"]["act2_standard"]==true)
            && job["act2_chance"]==true;
        let mut act2_fallbacks = Vec::new();''')
    text=change(text,'            let physical_timer = Instant::now();',
        '''            let sphere = through_act2 && d.environment().act2_sphere()
                && matches!(v.menu[native], EventChoice { .. });
            let physical_timer = Instant::now();''')
    text=change(text,'            let next = match step_result {','''            if sphere && step_result.is_ok() {
                act2_fallbacks.push(json!({"step":steps,"native":native,"mode":"native_fixed_blind_sweep"}));
            }
            let next = match step_result {''')
    return change(text,'            episode["act2_milestones"] = act2.value();',
        '''            episode["act2_milestones"] = act2.value();
            episode["act2_fallbacks"] = json!(act2_fallbacks);''')


def write(path,text):
    path.write_text(text,encoding="utf8")
    return path


def build_proof(output):
    sys.path.append(str(HERE.with_name("m1-rep-21-perf-1")))
    from native_build import proof_collect, proof_entry

    parent=read(OV/"native-proof.json")
    open_pin(parent["binary"])
    source=open_pin(parent["source"])
    tree=output/"proof-source"
    shutil.copytree(source.parents[2],tree)
    cargo=tree/"Cargo.toml"
    name="rep22_act2_proof"
    write(cargo,change(cargo.read_text("utf8"),'name="rep20_ov_proof"',f'name="{name}"'))
    src=tree/"src"
    collect=src/"bin/collect.rs"
    generator=proof_collect(source.read_text("utf8"))
    generator += '\ninclude!("act2_tape.rs");\n'
    generator=change(generator,'    let mut report = vec![];',
        '''    if jobs[0]["native_tape"].is_array() { audit_worlds(jobs,work); return; }
    let mut report = vec![];''')
    write(collect,generator)
    files=[cargo,collect]
    lib=src/"lib.rs"
    files.append(write(lib,lib.read_text("utf8")+"\npub mod perf21_clock;\n"))
    for original,destination in ((REPO/"engine/ComboNight/tape_audit.rs",src/"bin/act2_tape.rs"),
        (HERE.with_name("m1-rep-21-perf-1")/"native_clock.rs",src/"perf21_clock.rs"),
        (HERE.with_name("m1-rep-21-perf-1")/"proof_cache.rs",src/"bin/perf21_proof.rs")):
        shutil.copyfile(original,destination)
        files.append(destination)
    environment=src/"environment.rs"
    files.append(write(environment,sphere_environment(environment.read_text("utf8"))))
    entry=src/"outer_build.rs"
    files.append(write(entry,proof_entry(standard_query(entry.read_text("utf8")))))
    executable=compile_native(cargo,name,4,output/"proof-target")
    return dict(binary=pin(executable),upstream=parent["binary"],source=[pin(path) for path in files])


def build(output,complete=False):
    upstream = read(OUT / "native.json")
    open_pin(upstream["collector"])
    source = open_pin(upstream["wire"])
    tree = output / "source"
    shutil.copytree(source.parents[2], tree)
    cargo = tree / "Cargo.toml"
    name = "rep22_act2_0"
    cargo.write_text(change(cargo.read_text("utf8"), 'name="rep20_ov_deploy"', f'name="{name}"'), "utf8")
    collector = tree / "src/bin/collect.rs"
    evidence = collector.with_name("act2_evidence.rs")
    shutil.copyfile(HERE / evidence.name, evidence)
    public = tree / "src/outer_value.rs"
    generated=edit(source.read_text("utf8"))
    files=[cargo,collector,evidence,public]
    if complete:
        generated=complete_collector(generated)
        environment=tree/"src/environment.rs"
        files.append(write(environment,sphere_environment(environment.read_text("utf8"))))
        entry=tree/"src/outer_build.rs"
        files.append(write(entry,standard_query(entry.read_text("utf8"))))
    write(collector,generated)
    with public.open("a", encoding="utf8") as handle:
        handle.write('''
// Offline evidence only. The Act I/II policy callbacks never receive this stamp.
pub fn act2_rng_stamp(driver: &Driver) -> String {
    use std::{collections::hash_map::DefaultHasher, hash::{Hash, Hasher}};
    let mut digest = DefaultHasher::new();
    format!("{:?}", driver.environment().rm.run_state.rng).hash(&mut digest);
    format!("{:016x}", digest.finish())
}
''')
    binary = compile_native(cargo, name, 4, output / "target")
    proof = build_proof(output) if complete else None
    save(output / "artifact.json", dict(binary=pin(binary), upstream=upstream["collector"],
        outside_proof=upstream["proof"], source=[pin(path) for path in files],
        act2_proof=proof, sphere="native_fixed_blind_sweep" if complete else "unsupported"))
