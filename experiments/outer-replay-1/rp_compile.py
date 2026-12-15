"""Two separate native targets, original sealed source and a narrow evidence extension."""
from cradle import *
from rl_backend import compile_native,once


def modify(path,edits):
    code=path.read_text("utf8")
    for old,new in edits:
        code=once(code,old,new)
    path.write_bytes(code.encode())
    return pin(path)


def battle(tree):
    anchor='    drop(initialize);' if tree.name=="proof-source" else '    let (driver,_,root)=tp8_resume_root(driver,start,root,q)?;'
    return modify(tree/"src/outer_build.rs",[
        ('if enc.id!=gen.boss_id {return Err("boss_not_public_map_boss");}',
        '''if requested_act==3 && q["rr_last"]==true {
                if gen.second_boss_id!=Some(enc.id) {return Err("wrong_final_enemy");}
            } else if enc.id!=gen.boss_id {return Err("boss_not_public_map_boss");}'''),
        ('let first=map.boss.ok_or("missing_first_boss")?;',
        '''let first=if q["rr_last"]==true {map.second_boss.unwrap()}
                        else {map.boss.ok_or("missing_first_boss")?};'''),
        (anchor,
         '''    let mut root=root;
    if q["rp_glory"]==true && room==RoomType::Boss {
        root["rr_stage"]=json!(driver.environment().encounter().unwrap().2);
    }
'''+anchor)])


def build(version,which):
    check()
    verify_backend()
    source=PRIOR/"build3"
    previous=read(PREV/"results/engineering/build3/backend.json")
    assert previous==read(source/"backend.json")
    for ref in previous["source"]+previous["glory"]+[previous["proof3"],previous["collector"],previous["cargo"]]:
        open_pin(ref)
    root=JOB/version
    key="source" if which=="live" else "proof-source"
    tree=root/key
    if not tree.exists():
        shutil.copytree(source/key,tree)
    else:
        assert not (root/(which+".json")).exists()
        for path in ["src/outer_build.rs","src/bin/collect.rs"]+(["src/bin/act2_evidence.rs"] if which=="live" else []):
            shutil.copyfile(source/key/path,tree/path)
    changed=[battle(tree)]
    if which=="proof":
        changed.append(modify(tree/"src/bin/collect.rs",[
            ('if job["outer_query"]["terminal"]==true && replay["win"]==false {',
             '''if (job["outer_query"]["terminal"]==true || job["outer_query"]["rp_glory"]==true) && replay["win"]==false {
                        replay["rr_round"]=json!(d.environment().boss_progress(job["outer_query"]["enc"].as_str().unwrap()).2);''')]))
        target="rep22_act2_proof"
    else:
        # Keep line numbers at the two existing C admission failures unchanged.
        changed.append(modify(tree/"src/bin/collect.rs",[
           ('let mut trace=vec![];let mut turns=vec![];', 'let mut rr_units=vec![]; let mut trace=vec![];let mut turns=vec![];'),
           ('ending_refusals=0;\n                entry_step=steps;',
            'ending_refusals=0;if b>=3 {rr_units.push(json!([steps,id,b,d.environment().diagnostic_enemies()]));}\n                entry_step=steps;'),
           ('let episode=report.last_mut().unwrap();',
            '''let episode=report.last_mut().unwrap();
        episode["rr_entries"]=json!(rr_units);
        if status=="Death" {
            episode["rr_dead"]=json!(d.environment().diagnostic_enemies());
            episode["rr_round"]=json!(mapped.2);
        }'''),
           ('assert_eq!(&expected,reached.expect("planned C missing"));',
            'if Some(&expected)!=reached {eprintln!("C-end step={} ended={} death={} enc={:?} expected={} reached={:?}",steps,ended,death,encounter,expected,reached);}assert_eq!(&expected,reached.expect("planned C missing"));')]))
        changed.append(modify(tree/"src/bin/act2_evidence.rs",[
          ('let mut marks = Milestones::default(); let mut stamps=Vec::new();',
           'let mut marks = Milestones::default(); let mut stamps=Vec::new(); let mut trail=vec![]; let mut last=None;'),
          ('let old_floor = frame.view().run.floor;', '''let old_floor = frame.view().run.floor;
        if let (Some(b),Some((name,_,stage)))=(frame.view().combat,before) {
            if stage>=3 || name=="TOADPOLES_WEAK" {
                if last!=Some((name,b.round)) {
                    last=Some((name,b.round));
                    trail.push(json!([index,name,stage,b.round,b.hp,b.block,native.environment().diagnostic_enemies(),native.environment().diagnostic_ai()]));
                }
            }
        }'''),
          ('json!({"milestones": marks.value(),', '''let dead=native.environment().outcome()==Some(Outcome::Death);
    let end_units=if dead {json!(native.environment().diagnostic_enemies())} else {Value::Null};
    let end_round=if dead {json!(native.environment().boss_progress("").2)} else {Value::Null};
    let legal:Vec<_>=frame.view().menu.iter().enumerate().filter_map(|(k,a)|frame.native_index(k).map(|n|json!([n,format!("{a:?}")]))).collect();
    json!({"rr_legal":legal,"rr_trail":trail,"rr_dead":end_units,"rr_round":end_round,"milestones": marks.value(),''')]))
        target="rep_tp8_pool"
    check()
    binary=compile_native(tree/"Cargo.toml",target,5,JOB/("target-"+which))
    check()
    out=root/binary.name
    shutil.copyfile(binary,out)
    save(root/(which+".json"),dict(binary=pin(out),files=changed,patch=sha(HERE/"rp_compile.py"),
         base=pin(source/"backend.json"),cargo=pin(tree/"Cargo.lock")))
    print(which,pin(out),flush=True)


def publish(version):
    root=JOB/version
    a,b=[read(root/(n+".json")) for n in ("live","proof")]
    assert a["base"]==b["base"]
    for x in (a,b):
        open_pin(x["binary"])
        for f in x["files"]:
            open_pin(f)
    save(root/"backend.json",dict(collector=a["binary"],proof3=b["binary"],live=a,proof=b))
    print(pin(root/"backend.json"))


if __name__=="__main__":
    version,mode=sys.argv[1:]
    if mode=="both":
        for n in ("proof","live"):
            build(version,n)
        publish(version)
    elif mode=="seal":
        publish(version)
    else:
        build(version,mode)
