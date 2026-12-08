"""Isolated patch of the frozen native collector. Cache only the actual live B root."""
import os
import shutil
import subprocess
import sys

from paths1 import BUILD, HERE, OUT, PREVIOUS, PREVIOUS_BUILD, REPO, open_pin, pin, read, save, sha
from chance_build import change


def instrument_environment(text):
    return change(text, '''    pub fn paired_world(&self, seed: u64) -> Self {
        let mut copy = self.clone();''', '''    pub fn paired_world(&self, seed: u64) -> Self {
        self.paired_world_profile(seed).0
    }

    pub fn paired_world_profile(&self, seed: u64) -> (Self, u64, u64) {
        let start = std::time::Instant::now();
        let mut copy = self.clone();
        let cloned = start.elapsed().as_nanos() as u64;
        let seed_start = std::time::Instant::now();''').replace(
        '''        sts2_core::blindfold::blindfold_root(combat, seed);
        copy
    }''','''        sts2_core::blindfold::blindfold_root(combat, seed);
        (copy, cloned, seed_start.elapsed().as_nanos() as u64)
    }''',1)


def collector(text):
    text=change(text,'''    let mut report = vec![];
        let outside_policy=outside_net.map(Policy::new);
    let mut file = BufWriter::new(fs::File::create(work.join("rollout.bin")).unwrap());''','''    let mut file = BufWriter::new(fs::File::create(work.join("rollout.bin")).unwrap());
    let report = collect_batch(a, f, r, net, jobs, outside_net, None, &mut file);
    file.flush().unwrap();
    let serial = Instant::now();
    let encoded = serde_json::to_vec(&report).unwrap();
    let serial_ns = serial.elapsed().as_nanos();
    let write = Instant::now();
    fs::write(work.join("episodes.json"), &encoded).unwrap();
    if jobs[0]["profile1"]==true {
        let io = json!({"serialization_ns":serial_ns,"write_ns":write.elapsed().as_nanos(),"bytes":encoded.len()});
        fs::write(work.join("profile1.json"),serde_json::to_vec(&io).unwrap()).unwrap();
    }
}

fn collect_batch(a: &Assets, f: &Features, r: &Rules, net: &Policy, jobs: &Value,
                 outside_net: Option<&Net>, live: Option<(&Driver, View<'_>)>, file: &mut impl Write)
                 -> Vec<Value> {
    let mut report = Vec::new();
    let outside_policy = outside_net.map(Policy::new);''')
    text=change(text,'''    file.flush().unwrap();
    fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap()).unwrap()
}''','''    report
}''')
    text=change(text,'''        let mut d = if let Some(step) = audit_at {''','''        let mut profile = ChanceClock::default();
        let snapshot_timer = Instant::now();
        let mut d = if let Some((root, _)) = live {
            assert!(job["task"]=="C" && job["eval"]==true && sampled.is_some() && !train && !audit_capture);
            let (world, cloned, generated)=root.environment().paired_world_profile(sampled.unwrap());
            profile.snapshot_ns=cloned;
            profile.world_ns=generated;
            Driver::from_environment(world)
        } else if let Some(step) = audit_at {''')
    text=change(text,'''        let mut frame = d.observe();
        spire_engine::capacity::model::timing_start(job["timing"]==true);''','''        if live.is_none() {profile.snapshot_ns=snapshot_timer.elapsed().as_nanos() as u64;}
        let observe_timer=Instant::now();
        let mut frame = d.observe();
        profile.observe_ns=observe_timer.elapsed().as_nanos() as u64;
        if live.is_none() {spire_engine::capacity::model::timing_start(job["timing"]==true);}''')
    text=change(text,'''        if let Some(prefix) = job["prefix"].as_array().filter(|_|audit_at.is_none()) {''','''        if let Some(prefix) = job["prefix"].as_array().filter(|_|audit_at.is_none() && live.is_none()) {''')
    text=change(text,'''        if let Some(key) = sampled {
            assert!(practice && job["eval"]==true && !assisted);''','''        profile.prefix_ns=replay_clock.elapsed().as_nanos() as u64;
        if let Some((_, public)) = live {
            assert_eq!(public.combat, frame.view().combat, "live sample public board");
            assert_eq!(public.menu, frame.view().menu, "live sample legal bindings");
            assert_eq!(public.masked, frame.view().masked, "live sample legal mask");
            assert_eq!(public.run.deck, frame.view().run.deck, "live sample permanent deck");
        } else if let Some(key) = sampled {
            assert!(practice && job["eval"]==true && !assisted);''')
    text=change(text,'''            let mut physical = d.environment().clone();''','''            let copy_clock=Instant::now();
            let mut physical = d.environment().clone();
            profile.snapshot_ns+=copy_clock.elapsed().as_nanos() as u64;''')
    text=change(text,'''            d=Driver::from_environment(physical.paired_world(key));
            frame=d.observe();''','''            let (condition, cloned, generated)=physical.paired_world_profile(key);
            profile.snapshot_ns+=cloned;
            profile.world_ns+=generated;
            d=Driver::from_environment(condition);
            let observe_timer=Instant::now();
            frame=d.observe();
            profile.observe_ns+=observe_timer.elapsed().as_nanos() as u64;''')
    text=change(text,'''            let s = enc.encode(v, a);
            let mut filtered;''','''            let encode_timer=Instant::now();
            let s = enc.encode(v, a);
            let mut filtered;''')
    text=change(text,'''            let temp=job["temperature"].as_f64().unwrap_or(1.) as f32;
            let pred=''','''            let temp=job["temperature"].as_f64().unwrap_or(1.) as f32;
            profile.actor_encoding_ns+=encode_timer.elapsed().as_nanos() as u64;
            let actor_timer=Instant::now();
            let pred=''')
    text=change(text,'''            if job["audit_menu"]==true {menus.push(json!([pred.logits''','''            profile.actor_forward_ns+=actor_timer.elapsed().as_nanos() as u64;
            profile.actor_calls+=1;
            if job["audit_menu"]==true {menus.push(json!([pred.logits''')
    text=change(text,'''                let allowed = job["chance_online"]==true && practice && sampled.is_none() &&''','''                let identify=Instant::now();
                let allowed = job["chance_online"]==true && practice && sampled.is_none() &&''')
    text=change(text,'''                    chance_root:Option<Value>,
                }''','''                    chance_root:Option<Value>,
                    #[serde(skip_serializing_if="Option::is_none")]
                    chance_samples:Option<Vec<Value>>,
                }''')
    text=change(text,'''                let query=Query{c_menu:&choices,fast1_cards:&card_table.rows,deck:&v.run.deck,
                    score_only:!reference,future_packets:&packets,chance_root}; println!("{}",serde_json::to_string(&query).unwrap());std::io::stdout().flush().unwrap();''','''                profile.identify_ns+=identify.elapsed().as_nanos() as u64;
                let chance_samples = if allowed && job["chance_cached"]==true {
                    let key_pipe=Instant::now();
                    println!("{}",json!({"chance_key_request":steps}));
                    std::io::stdout().flush().unwrap();
                    let mut line=String::new();
                    std::io::stdin().read_line(&mut line).unwrap();
                    let keys:Vec<u64>=serde_json::from_str(line.trim()).expect("condition keys");
                    profile.key_pipe_ns+=key_pipe.elapsed().as_nanos() as u64;
                    assert!((1..=2).contains(&keys.len()));
                    let native_timer=Instant::now();
                    let previous_history=HIST_ENABLED.with(|flag|flag.get());
                    assert!(!previous_history,"live CHANCE is first-act deployment only");
                    let samples=cache_samples(a,f,r,net,job,&d,v,baseline,&keys);
                    profile.sample_ns+=native_timer.elapsed().as_nanos() as u64;
                    Some(samples)
                } else {None};
                let query=Query{c_menu:&choices,fast1_cards:&card_table.rows,deck:&v.run.deck,
                    score_only:!reference,future_packets:&packets,chance_root,chance_samples};
                let query_time=Instant::now();
                let wire=serde_json::to_string(&query).unwrap();
                profile.query_serial_ns+=query_time.elapsed().as_nanos() as u64;
                let writetime=Instant::now();
                println!("{}",wire);std::io::stdout().flush().unwrap();
                profile.query_write_ns+=writetime.elapsed().as_nanos() as u64;''')
    text=change(text,'''        if let Some(tape)=forced.filter(|_|steps<force_len) {''','''        let binding_timer=Instant::now();
        if let Some(tape)=forced.filter(|_|steps<force_len) {''')
    text=change(text,'''            assert_eq!(frame.native_index(local),Some(native));
            if job["open"]''','''            assert_eq!(frame.native_index(local),Some(native));
            profile.binding_ns+=binding_timer.elapsed().as_nanos() as u64;
            if job["open"]''')
    text=change(text,'''            let step_result = if stop_c && combat {''','''            let physical_timer = Instant::now();
            let step_result = if stop_c && combat {''')
    text=change(text,'''                            steps += 1;
                            endpoint =''','''                            profile.physics_ns+=physical_timer.elapsed().as_nanos() as u64;
                            steps += 1;
                            endpoint =''')
    text=change(text,'''            BOUNDARIES.with(|buf|for board in buf.borrow_mut().drain(..){c_rows.push(json!([steps,board]));});''','''            profile.physics_ns+=physical_timer.elapsed().as_nanos() as u64;
            BOUNDARIES.with(|buf|for board in buf.borrow_mut().drain(..){c_rows.push(json!([steps,board]));});''')
    text=change(text,'''        if chance_events { episode["chance_events"]=json!(action_events); }''','''        if chance_events { episode["chance_events"]=json!(action_events); }
        if job["profile1"]==true { episode["profile1"]=json!(profile); }''')
    return text+"\n"+(HERE/"cache_samples.rs").read_text("utf8")


def main():
    old=read(PREVIOUS/"online-build.json")
    for ref in old.values():
        if isinstance(ref,dict):
            open_pin(ref)
    src=PREVIOUS_BUILD/"online"
    revision=sys.argv[1] if len(sys.argv)>1 else "1"
    assert revision in ("1","2","3")
    dst=BUILD/("source" if revision=="1" else f"source-r{revision}")
    binary="rep18_chance1" if revision=="1" else f"rep18_chance1_r{revision}"
    shutil.copytree(src,dst)
    for name,fn in [("src/bin/collect.rs",collector),("src/environment.rs",instrument_environment)]:
        t=dst/name
        t.write_bytes(fn(t.read_text("utf8")).encode("utf8"))
    cargo=dst/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"),'name="rep18_online"',f'name="{binary}"').encode())
    tools=REPO.parent/"infra3a-tools"
    bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    target=BUILD/"target"
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],
             CARGO_TARGET_DIR=str(target),CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--locked","--release","-j","9",
                    "--features","rep3-probe","--bin",binary,"--manifest-path",cargo],env=env,check=True)
    save(OUT/"build.json",dict(binary=pin(target/"release"/f"{binary}.exe"),
                              source=pin(dst/"src/bin/collect.rs"),environment=pin(dst/"src/environment.rs"),
                              original=old["binary"],proof=read(PREVIOUS/"build.json")["proof"]["binary"],
                              recipe=sha(HERE/"build1.py"),cache=sha(HERE/"cache_samples.rs")))


if __name__=="__main__":
    main()
