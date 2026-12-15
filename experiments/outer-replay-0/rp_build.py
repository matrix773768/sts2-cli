"""Patch only an isolated, hash-checked copy of the TP8/ORL0 native engine."""
import shutil
from rp_env import HERE, JOB, BACKEND, open_pin, pin, read, save, check, sha, verify_backend
from rl_backend import compile_native, once


def glory(tree):
    path=tree/"src/outer_build.rs"
    src=once(path.read_text("utf8"),'let requested_act = if q["act2_standard"]',
             'let requested_act = if q["rp_glory"]==true {3} else if q["act2_standard"]')
    src=once(src,"let catalog = if requested_act == 2 {",'''let catalog = if requested_act == 3 {
        sts2_content::encounters::act3_glory::ACT3_ENCOUNTERS
    } else if requested_act == 2 {''')
    src=once(src,"rs.current_room=Some(Room::new(room));",'''rs.current_room=Some(Room::new(room));
    if requested_act==3 {
        if room==RoomType::Boss {
            let map=rs.current_act_map.as_ref().ok_or("missing_glory_map")?;
            if map.second_boss.is_none(){return Err("missing_double_boss");}
            let first=map.boss.ok_or("missing_first_boss")?;
            rs.current_room.as_mut().unwrap().map_coord=Some(map.point(first).coord);
        } else if room!=RoomType::Elite {return Err("glory_only_elites_or_first_boss");}
    }''')
    src+='''
pub fn rp_map_boss(d:&Driver)->Option<&'static str>{
    let rs=&d.environment().rm.run_state;
    if rs.act_index!=3 || rs.current_act_map.as_ref()?.boss.is_none(){return None;}
    rs.generated_rooms.get(2).map(|x|x.boss_id)
}
'''
    path.write_bytes(src.encode())
    return pin(path)


def build(version):
    check()
    verify_backend()
    root = JOB/version
    tree = root/"source"
    src = open_pin(BACKEND["wire"]).parents[2]
    upstream = read(open_pin(BACKEND["parent"]))
    original = open_pin(BACKEND["parent"]).parent/"source"
    for ref in upstream["source"]:
        path = open_pin(ref)
        if path.is_relative_to(original) and path.name != "collect.rs":
            assert sha(src/path.relative_to(original)) == ref["sha256"]
    shutil.copytree(src,tree)
    collector = tree/"src/bin/collect.rs"
    code = collector.read_text("utf8")
    assert code.count("chance_act2 && v.run.act==2") == 2
    code = code.replace("chance_act2 && v.run.act==2","chance_act2 && matches!(v.run.act,2|3)")
    code = once(code, 'public.run.act == 2 && job["act2_chance"]',
                      'matches!(public.run.act,2|3) && job["act2_chance"]')
    code = once(code, 'if won_stage==2 && through_act2 {','if won_stage==2 && through_act2 && job["rp_three"]!=true {')
    code = once(code, 'if job["ov_control"]==true && (job["outer_rl"]', '''
            if job["rp_three"]==true && ov_decision["kind"]=="fixed" {
                if let Some(extra)=act2_evidence::extra(&frame,native) {ov_decision=extra;}
            }
            if job["ov_control"]==true && (job["outer_rl"]''')
    code = once(code, '"decision":ov_decision,"step":steps,"legal":',
        '''"decision":ov_decision,"step":steps,"offers":act2_evidence::offers(&frame),
                    "preview":if job["rp_oracle"]==true && ov_decision["kind"]=="route" &&
                       steps>=job["rp_from"].as_u64().unwrap_or(0) as usize {
                        act2_evidence::preview(&d,&frame,&ov_decision)
                    }else{Value::Null},"legal":''')
    code = once(code, '"opts":opts,"base":baseline,"action":native,"ov":ov_decision,',
        '''"opts":opts,"base":baseline,"action":native,"ov":ov_decision,
           "rp_rng":spire_engine::outer_value::act2_rng_stamp(&d),''')
    collector.write_bytes(code.encode())
    evidence = tree/"src/bin/act2_evidence.rs"
    code = once(evidence.read_text("utf8"), "let mut marks = Milestones::default();",
                "let mut marks = Milestones::default(); let mut stamps=Vec::new();")
    code = once(code, "let before = native.environment().encounter();",'''
        if frame.view().combat.is_none() {
            stamps.push(json!([index,outer_value::act2_rng_stamp(&native)]));
        }
        let before = native.environment().encounter();''')
    code = once(code, '"steps": tape.len(), "death":', '''"steps": tape.len(), "rp_stamps":stamps,
        "rp_end": view(&native,&frame), "victory":native.environment().outcome()==Some(Outcome::Victory),
        "death":''')
    extra={}
    if version!="build1":
        code=once(code,'"rp_stamps":stamps,','"rp_stamps":stamps,"glory":spire_engine::outer_build::rp_map_boss(&native),')
        path=open_pin(BACKEND["proof"]).parents[2]
        artifact=read(path/"artifact.json")["act2_proof"]
        assert artifact["binary"]==BACKEND["proof"]
        for file in artifact["source"]:
            open_pin(file)
        verify=root/"proof-source"
        shutil.copytree(path/"proof-source",verify)
        extra["glory"]=[glory(tree),glory(verify)]
        check()
        other=compile_native(verify/"Cargo.toml","rep22_act2_proof",5,JOB/"target-proof")
        shutil.copyfile(other,root/other.name)
        extra["proof3"]=pin(root/other.name)
    evidence.write_bytes(code.encode()+b"\n"+(HERE/"rp_extension.rs").read_bytes())
    check()
    # Different revisions of spire-engine share a package id. Never reuse proof artifacts here.
    binary = compile_native(tree/"Cargo.toml","rep_tp8_pool",5,JOB/("target" if version=="build1" else "target-live"))
    out = root/binary.name
    shutil.copyfile(binary,out)
    save(root/"backend.json",dict(**extra,parent=BACKEND,collector=pin(out),source=[pin(collector),pin(evidence)],
        patch=sha(HERE/"rp_build.py"),extension=sha(HERE/"rp_extension.rs"),cargo=pin(tree/"Cargo.lock")))
    print(pin(out))


if __name__ == "__main__":
    import sys
    build(sys.argv[1])
