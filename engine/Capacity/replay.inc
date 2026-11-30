// Thread CPU cycles count running work; wall time also includes preemption.
#[cfg(windows)]
fn thread_cycles() -> u64 {
    extern "system" { fn GetCurrentThread() -> isize; fn QueryThreadCycleTime(thread:isize, cycles:*mut u64)->i32; }
    let mut cycles=0;
    assert_ne!(unsafe {QueryThreadCycleTime(GetCurrentThread(), &mut cycles)},0);
    cycles
}
#[cfg(not(windows))]
fn thread_cycles() -> u64 {0}
// Each model scores the same frozen sequence. Exclude reset/setup. A step already
// projects its successor; time an independent projection outside the closed-loop sum.
fn replay(exp: &Path, a: &Assets, mut decide: impl FnMut(&Sample) -> (usize, i32)) -> Value {
    let tape = read_json(&exp.join("m1-rep-0/panel.json"));
    let actions = tape["prefix"].as_array().unwrap();
    let mut times: [Vec<u64>; 5] = Default::default();
    let mut allocated = vec![];
    let mut bytes = vec![];
    let mut selections = vec![];
    let trace=std::env::var_os("REP3D_TAIL").is_some();
    let mut samples=vec![];
    let mut whole = 0u64;
    for rep in 0..4 {
        let mut d = Driver::new(tape["seed"].as_u64().unwrap() as u32);
        let mut e = Encoder::default();
        let mut frame = d.observe();
        for (index,action) in actions.iter().enumerate() {
            let cycles=if trace {thread_cycles()} else {0};
            let t = Instant::now();
            std::hint::black_box(d.observe());
            let projection = t.elapsed().as_nanos() as u64;
            let t = Instant::now();
            let calls = CALLS.load(Relaxed);
            let b = BYTES.load(Relaxed);
            let sample = e.encode(frame.view(), a);
            let encode = t.elapsed().as_nanos() as u64;
            let (choice, native) = decide(sample);
            assert_eq!(frame.native_index(choice), Some(native as usize));
            let from_frame = t.elapsed().as_nanos() as u64;
            if trace && rep>0 {
                samples.push([index as u64, sample.entities.len() as u64, sample.actions.len() as u64,
                    projection+from_frame,thread_cycles()-cycles]);
            }
            let idx = action.as_u64().unwrap() as usize;
            frame = d.step(&frame, idx).unwrap();
            let full = t.elapsed().as_nanos() as u64;
            let nc = CALLS.load(Relaxed) - calls;
            let nb = BYTES.load(Relaxed) - b;
            if rep == 0 {
                selections.push(native)
            }
            if rep > 0 {
                whole += full;
                for (i, n) in [
                    projection,
                    encode,
                    from_frame,
                    from_frame + projection,
                    full,
                ]
                .into_iter()
                .enumerate()
                {
                    times[i].push(n)
                }
                allocated.push(nc as u64);
                bytes.push(nb as u64)
            }
        }
    }
    json!({"tail_state_entities_actions_ns_cycles":samples,"states":3*actions.len(),"greedy":selections,"project_encode_from_frame_decision_with_step_ns":times.map(stats),
        "with_step_states_s":(3*actions.len())as f64*1e9/whole as f64,"allocations_with_step":stats(allocated),"allocated_bytes_with_step":stats(bytes)})
}
