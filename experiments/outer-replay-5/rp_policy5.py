"""First-boss-only action constraints, with baseline and SF8 preserved. Independent map trace."""
from domain5 import *
from rp_native5 import fingerprint,compile_native,once,trace,seal


def variant(code):
    def patch(a,b):
        nonlocal code
        code=once(code,a,b)
    patch("        let baseline=p.actions[idx][2] as usize;",'''        let pre_policy=p.actions[idx][2] as usize;
        let rp5_mode=if steps>=force_len && encounter.is_some_and(|e|e.2==3) {
            job["rp5_mode"].as_u64().unwrap_or(0) as u8
        }else{0};
        assert!(rp5_mode<=2);
        let baseline=if rp5_forbid(v,pre_policy,rp5_mode) {
            rp5_allowed(v,all_ranked(v,&ranked_actions(&p,&pred.logits)),rp5_mode)[0]
        }else{pre_policy};''')
    patch('log["actor"]=json!(baseline);','''log["actor"]=json!(baseline);
                if rp5_mode>0 {
                    log["rp5_rule"]=json!({"mode":rp5_mode,"before":pre_policy,
                        "before_action":format!("{:?}",v.menu[pre_policy]),"chosen_action":format!("{:?}",v.menu[baseline]),
                        "blocked":(0..v.menu.len()).filter(|&i|v.masked!=Some(i) && rp5_forbid(v,i,rp5_mode)).collect::<Vec<_>>()});
                }''')
    patch("process.as_mut(),tp8_early);","process.as_mut(),tp8_early,rp5_mode);")
    patch("early_c:bool)->OpenMenu{","early_c:bool,rp5_mode:u8)->OpenMenu{")
    patch("let ranked=all_ranked(frame.view(),prior);","let ranked=rp5_allowed(frame.view(),all_ranked(frame.view(),prior),rp5_mode);")
    patch("let order=open_scores(after.view(),a,f,r,net,&mut actor,memo.as_deref_mut());",
          "let order=rp5_allowed(after.view(),open_scores(after.view(),a,f,r,net,&mut actor,memo.as_deref_mut()),rp5_mode);")
    patch("        let binding_timer=Instant::now();",'''        let binding_timer=Instant::now();
        if steps>=force_len && encounter.is_some_and(|e|e.2==3) && job["rp5_mode"].is_number() {
            assert!(!rp5_forbid(v,native,job["rp5_mode"].as_u64().unwrap() as u8));
        }''')
    return code+"\n"+(HERE/"rp_reserve5.rs").read_text("utf8")


def diagnostic(code):
    # Include the public map object, not the empty legacy RunFacts.map placeholder.
    code=trace(code)
    code=once(code,"json!(v.run.map)","json!(v.map)")
    code=once(code,'"units":native.environment().diagnostic_enemies(),"ai":native.environment().diagnostic_ai()',
         '''"units":native.environment().diagnostic_enemies(),"ai":native.environment().diagnostic_ai(),
                       "incoming":b.enemies.iter().filter_map(|x|x.attack).map(|(a,n)|i64::from(a.max(0))*i64::from(n)).sum::<i64>(),
                       "max":b.max_hp,"menu":v.menu.iter().enumerate().filter_map(|(j,m)|frame.native_index(j).map(|raw|json!([raw,format!("{m:?}")]))).collect::<Vec<_>>()''')
    return code


def build(which,version):
    gate(2500000000)
    verify_backend()
    spec=sealed()
    assert which in ("live","proof") and version.isalnum() and version.startswith("stage5b")
    for f in spec[which]["files"]+[spec[which]["binary"],spec[which]["cargo"]]:
        open_pin(f)
    root=JOB/version
    root.mkdir(exist_ok=True)
    assert not (root/(which+".json")).exists()
    folder="proof-source" if which=="proof" else "source"
    source=SECOND/"stage2"/folder
    tree=root/folder
    if not tree.exists():
        shutil.copytree(source,tree)
    orig=fingerprint(source)
    assert orig==read(JOB/"stage5a"/(which+".json"))["input"]
    def patch(name,fn):
        path=tree/"src"/name
        value=fn((source/"src"/name).read_text("utf8"))
        path.write_bytes(value.encode())
    if which=="proof":
        patch("bin/collect.rs",lambda code:once(code,'job["act2_replay"].as_array().unwrap())}).collect();',
            'job["act2_replay"].as_array().unwrap(),job["rp5_trace"]==true)}).collect();'))
        patch("bin/act2_evidence.rs",diagnostic)
    else:
        patch("bin/collect.rs",variant)
    after=fingerprint(tree)
    for k,h in after["files"].items():
        if orig["files"].get(k)!=h:
            assert k in ("src/bin/collect.rs","src/bin/act2_evidence.rs")
    name="rep22_act2_proof" if which=="proof" else "rep_tp8_pool"
    print("build",version,which,orig["digest"],after["digest"],flush=True)
    exe=compile_native(tree/"Cargo.toml",name,3,JOB/("target5b-"+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(tree)==after
    shutil.copyfile(exe,out)
    save(root/(which+".json"),dict(binary=pin(out),base=spec[which]["binary"],input=orig,output=after,
        cargo=pin(tree/"Cargo.lock"),patch=sha(HERE/"rp_policy5.py"),rule=sha(HERE/"rp_reserve5.rs"),
        tracer=sha(HERE/"rp_native5.py")))
    print(pin(out),flush=True)


if __name__=="__main__":
    mode,name=sys.argv[1:]
    if mode=="seal":
        seal(name)
    else:
        build(mode,name)
