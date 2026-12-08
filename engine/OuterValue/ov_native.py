"""Build isolated research binaries from the attested OUTER-0 source pair."""
import shutil
import sys

from ov_paths import BUILD, HERE, OUT, PRIOR, open_pin, pin, read, save, sha
from build21 import change, compile_native


def collector(text):
    anchor = '        let mut steps = 0;'
    text = change(text, anchor, anchor + '''
        let mut ov_rng = StdRng::seed_from_u64(job["ov_explore_key"].as_u64().unwrap_or(0));
        let ov_epsilon = job["ov_epsilon"].as_u64().unwrap_or(0) as u8;
        assert!(matches!(ov_epsilon, 0 | 20 | 50));
        let mut ov_decision = Value::Null;
        let mut ov_fights = Vec::new();
''')
    text = change(text, '                entry_hp=hp(v);', '''                entry_hp=hp(v);
                if job["ov_record"]==true {
                    ov_fights.push(json!({"step":steps,"floor":v.run.floor,"enc":id,"room":room,
                        "entry":spire_engine::outer_value::snapshot(&d,&frame)}));
                }''')
    text = change(text, '        if let PickCardReward{idx:choice}=v.menu[native]', '''        if record && job["ov_record"]==true {
            let cards=if opts.is_array(){json!(ledger.cards)}else{Value::Null};
            (native,ov_decision)=spire_engine::outer_value::explore(&d,&frame,native,&opts,&cards,ov_epsilon,&mut ov_rng);
        }
        if let PickCardReward{idx:choice}=v.menu[native]''')
    text = change(text, '"opts":opts,"base":baseline,"action":native,"mask":v.masked', '''"opts":opts,"base":baseline,"action":native,"ov":ov_decision,
                "ov_pre":if job["ov_record"]==true{spire_engine::outer_value::snapshot(&d,&frame)}else{Value::Null},"mask":v.masked''')
    text = change(text, '                    detailed.last_mut().unwrap()["post"]=post;', '''                    detailed.last_mut().unwrap()["post"]=post;
                    if job["ov_record"]==true {
                        let row=detailed.last_mut().unwrap();
                        row["ov_post"]=spire_engine::outer_value::snapshot(&d,next);
                    }''')
    text = change(text, '        if outer_battle {\n            episode["outer_root"]=outer_root;', '''        if job["ov_record"]==true {
            episode["ov_fights"]=json!(ov_fights);
            episode["ov_end"]=spire_engine::outer_value::snapshot(&d,&frame);
        }
        if outer_battle {
            episode["outer_root"]=outer_root;
            if job["outer_query"]["terminal"]==true && episode["status"]=="Death" {
                episode["ov_enemies"]=json!(d.environment().diagnostic_enemies());
            }''')
    return text


def proof(text):
    anchor = '        let mut outer_root=Value::Null;'
    text = change(text, anchor, anchor + '''
        if let Some(tape)=job["ov_transcript"].as_array() {
            let checked=spire_engine::outer_value::transcript(d,tape)
                .unwrap_or_else(|e|json!({"status":"Unresolved","reason":e}));
            report.push(json!({"ov_transcript":checked,"search_log":[]}));
            continue;
        }
''')
    anchor = '                    replay["outer_after"]=spire_engine::outer_build::inventory(d.environment(),&end);'
    return change(text, anchor, anchor + '''
                    if job["outer_query"]["terminal"]==true && replay["win"]==false {
                        replay["ov_enemies"]=json!(d.environment().diagnostic_enemies());
                    }
''')


def entry(text):
    anchor = '    let (driver,frame)=replay(driver,q["prefix"].as_array().ok_or("source_prefix")?)?;'
    return change(text, anchor, '''    if q["terminal"]==true {
        let (driver,frame)=crate::outer_value::prepare_terminal(driver,q)?;
        let env=driver.environment();
        let before=inventory(env,&frame);
        let (enc,room,_)=env.encounter().ok_or("opened_without_boss")?;
        let root=json!({"entry_hp":before["hp"],"source":before,"entered":before,
            "initial":public_frame(&frame),"encounter":enc,"room":room,
            "boss_roster":env.diagnostic_enemies()});
        let (driver,frame)=replay(driver,prefix)?;
        return Ok((driver,frame,root));
    }
''' + anchor)


def build(role):
    upstream = read(PRIOR / f"native-{role}.json")
    source = open_pin(upstream["source"]).parents[2]
    attempt = 1
    while (root := BUILD / f"{role}-{attempt}").exists():
        attempt += 1
    shutil.copytree(source, root)
    binary = f"rep20_ov_{role}"
    cargo = root / "Cargo.toml"
    cargo.write_text(change(cargo.read_text("utf8"), f'name="rep20_outer_{role}"', f'name="{binary}"'), "utf8")
    wire = root / "src/bin/collect.rs"
    wire.write_text({"collector": collector, "proof": proof}[role](wire.read_text("utf8")), "utf8")
    outer = root / "src/outer_build.rs"
    outer.write_text(entry(outer.read_text("utf8")), "utf8")
    lib = root / "src/lib.rs"
    with lib.open("ab") as stream:
        stream.write(b"\npub mod outer_value;\n")
    native = root / "src/outer_value.rs"
    shutil.copyfile(HERE / "ov_entry.rs", native)
    exe = compile_native(cargo, binary, 4, BUILD / f"target-{role}-{attempt}")
    save(OUT / f"native-{role}.json", dict(binary=pin(exe), source=pin(wire), entry=pin(outer), module=pin(native),
                                           upstream=upstream, recipe=sha(HERE / "ov_native.py")))


if __name__ == "__main__":
    build(sys.argv[1])
