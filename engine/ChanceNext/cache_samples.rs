#[derive(Default,serde::Serialize)]
struct ChanceClock {
    prefix_ns:u64, snapshot_ns:u64, world_ns:u64, observe_ns:u64,
    actor_encoding_ns:u64, actor_forward_ns:u64, actor_calls:u64,
    binding_ns:u64, physics_ns:u64, identify_ns:u64,
    key_pipe_ns:u64, sample_ns:u64, query_serial_ns:u64, query_write_ns:u64,
}

fn cache_samples(a:&Assets, f:&Features, r:&Rules, net:&Policy, job:&Value,
                 root:&Driver, public:View<'_>, actor:usize, keys:&[u64]) -> Vec<Value> {
    let trace=job["chance_trace"]==true;
    let batch=Value::Array(keys.iter().map(|key|json!({
        "seed":job["seed"],"rng":job["rng"],"task":"C","eval":true,"sample":false,"assist":false,
        "prefix":[],"open":true,"search":false,"chance_first_c":true,"paired_sample":key,"audit_force":[actor],
        "enc":job["enc"],"local":job["local"],"prune":job["prune"],"upgrade":job["upgrade"],
        "temperature":job["temperature"],"profile1":true,"chance_events":trace,"detail":trace,
    })).collect());
    let results=collect_batch(a,f,r,net,&batch,None,Some((root,public)),&mut std::io::sink());
    keys.iter().zip(results).map(|(key,mut row)|{
        let obj=row.as_object_mut().unwrap();
        obj.retain(|k,_|matches!(k.as_str(),"status"|"steps"|"settled"|"chance_actions"|"chance_endpoint"|"chance_events"|"rows"|"profile1"));
        obj.insert("key".into(),json!(key));
        row
    }).collect()
}
