"""Extend the attested wire to a one-shot entry, whole-act B route, and isolated stop guard."""
import os
import shutil
import subprocess
import sys

from paths21 import BUILD, HERE, OUT, PREVIOUS, REPO, open_pin, pin, read, save, sha
from chance_build import change


def patch(text):
    text = change(text,'let mut interventions=vec![];', '''let mut interventions=vec![];
        let mut ending_refusals=0usize;''')
    text = change(text,'                entry_step=steps; deck=', '''                ending_refusals=0;
                entry_step=steps; deck=''')
    text = change(text,'(job["first_probe"]==true || (job["first_live"]==true && legal>1)) {',
                  '''(job["first_probe"]==true || (legal>1 &&
                    (job["first_live"]==true || job["first_at"].as_u64()==Some(steps as u64)) &&
                    matches!(log["stats"]["reference_stop"].as_str(),Some("unknown_draw"|"mechanism_rng")))) {''')
    text = change(text,"                    score_only:!reference,future_packets:&packets,chance_root,chance_samples};",
                  '''                    score_only:!reference,future_packets:&packets,chance_root,chance_samples,
                    room:encounter.map(|e|e.1).unwrap_or("Unknown")};''')
    text = change(text,"                    future_packets:&'a [Value],",
                  """                    future_packets:&'a [Value],
                    room:&'a str,""")
    text = change(text,'''                let allowed = job["chance_online"]==true && practice && sampled.is_none() &&
                    !reference''','''                let hard=encounter.is_some_and(|e|matches!(e.1,"Elite"|"Boss"));
                let enabled=job["chance_online"]==true || (job["chance_hard"]==true && hard);
                let allowed = enabled && (practice || (job["chance_full"]==true && v.run.act==1)) &&
                    sampled.is_none() && !reference''')
    text = change(text,'''json!({"tape":tape,"actor":baseline,"board":v.combat,"masked":v.masked})''',
                  '''json!({"tape":tape,"actor":baseline,"board":v.combat,"masked":v.masked,"entry_step":entry_step})''')
    text = change(text,'''                if reference || forced {
                    queued = choices[chosen]["actions"]''',
                  '''                let mut execution=chosen;
                if let Some(limit)=job["ending_budget"].as_u64() {
                    assert!(sampled.is_none() && limit>=1);
                    let win = if reference || forced {
                        let mut best=None;
                        for (idx,option) in choices.iter().enumerate() {
                            let end=&option["end"];
                            if end["terminal"]==true {
                                if let Some(hp)=end["hp"].as_i64().filter(|&hp|hp>0) {
                                    if best.is_none_or(|(_,score)|hp>score) { best=Some((idx,hp)); }
                                }
                            }
                        }
                        best
                    } else {None};
                    if let Some((idx,hp))=win {
                        if choices[chosen]["end"]["terminal"]==true && choices[chosen]["end"]["hp"].as_i64().unwrap_or(0)>0 {
                            ending_refusals=0;
                        } else {
                            ending_refusals+=1;
                            if ending_refusals>=limit as usize {
                                execution=idx;
                                log["ending_recovery"]=json!({"planned":chosen,"executed":idx,
                                    "refusals":ending_refusals,"win_hp":hp,"current_hp":v.combat.unwrap().hp});
                            }
                        }
                    } else {ending_refusals=0;}
                }
                if reference || forced {
                    queued = choices[execution]["actions"]''')
    text = change(text,'''                    expected = choices[chosen]["end"].clone();''',
                  '''                    expected = choices[execution]["end"].clone();''')
    text = change(text,'''            if choices.len()>=2 {log["fast1_echoed_options"]''',
                  '''            if choices.len()<2 {ending_refusals=0;}
            if choices.len()>=2 {log["fast1_echoed_options"]''')
    return text


def compile_native(cargo,binary,lanes,target=None):
    tools=REPO.parent/"infra3a-tools"
    bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    target=target or BUILD/"target"
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--locked",
                    "--release","-j",str(lanes),"--features","rep3-probe","--bin",binary,
                    "--manifest-path",cargo],check=True,env=env)
    return target/"release"/f"{binary}.exe"


def fail_closed(text):
    text=change(text,'''            assert_eq!(public.combat, frame.view().combat, "live sample public board");
            assert_eq!(public.menu, frame.view().menu, "live sample legal bindings");
            assert_eq!(public.masked, frame.view().masked, "live sample legal mask");
            assert_eq!(public.run.deck, frame.view().run.deck, "live sample permanent deck");''','''
            let sampled = frame.view();
            if public.combat != sampled.combat || public.menu != sampled.menu ||
                    public.masked != sampled.masked || public.run.deck != sampled.run.deck {
                let before=serde_json::to_value(public.combat).unwrap();
                let after=serde_json::to_value(sampled.combat).unwrap();
                let mut differences:Vec<String> = before.as_object().into_iter()
                    .flat_map(|b|b.keys()).filter(|k|before[*k]!=after[*k]).cloned().collect();
                if public.menu != sampled.menu { differences.push("legal_bindings".into()); }
                if public.masked != sampled.masked { differences.push("legal_mask".into()); }
                if public.run.deck != sampled.run.deck { differences.push("permanent_deck".into()); }
                report.push(json!({"status":"ConditionalPublicMismatch","steps":0,"settled":[],
                    "chance_actions":[],"profile1":profile,"rejected_public_fields":differences}));
                continue;
            }''')
    return change(text,'"chance_events"|"rows"|"profile1"));',
                  '"chance_events"|"rows"|"profile1"|"rejected_public_fields"));')


def resource():
    old=read(PREVIOUS/"build-r2.json")["parent"]["proof"]
    original=open_pin(old).parents[2]/"proof"
    root=BUILD/"resource-proof"
    shutil.copytree(original,root)
    projection=root/"src/public.rs"
    projection.write_bytes(change(projection.read_text("utf8"),'| "Nunchaku"','| "Nunchaku" | "LizardTail"').encode())
    paired=root/"src/bin/paired.rs"
    code=change(paired.read_text("utf8"),"    let entry = hp(root);",
                '''    let entry = hp(root);
    let before_resources=json!([maxhp(root),root.run.gold,root.run.relics,root.run.potions]);''')
    code=change(code,'"after":[maxhp(view),','"before_resources":before_resources,"after":[maxhp(view),')
    paired.write_bytes(code.encode())
    binary="rep18_chance21_resource"
    cargo=root/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"),'name="rep12g"',f'name="{binary}"').encode())
    save(OUT/"resource-build.json",dict(binary=pin(compile_native(cargo,binary,3)),source=pin(paired),
        projection=pin(projection),proof_parent=old,recipe=sha(HERE/"build21.py")))


def main(revision):
    if revision=="resource":
        resource()
        return
    assert revision.isdigit()
    old=read(PREVIOUS/"build-r2.json")
    old_root=open_pin(old["source"]).parents[2]
    old_exe=open_pin(old["binary"])
    root=BUILD/f"source-r{revision}"
    binary=f"rep18_chance21_r{revision}"
    shutil.copytree(old_root,root)
    address=root/"src/bin/collect.rs"
    code=patch(address.read_text("utf8"))
    if revision in ("2","3"):
        code=fail_closed(code)
    address.write_bytes(code.encode("utf8"))
    cargo=root/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"),f'name="{old_exe.stem}"',f'name="{binary}"').encode())
    target=BUILD/"fallback-target" if revision=="3" else None
    save(OUT/f"build-r{revision}.json",dict(binary=pin(compile_native(cargo,binary,3 if target else 5,target)),source=pin(address),
          previous=old,recipe=sha(HERE/"build21.py")))


if __name__=="__main__":
    main(sys.argv[1] if len(sys.argv)>1 else "1")
