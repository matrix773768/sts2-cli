"""Compile a scoped whole-run bridge and a separate physical-tape auditor."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import os
import shutil
import subprocess

from night_paths import ASSET, OUT, RAW, REPO, seal, sha

BASE = ASSET/"engine-builds/infra-fast-1/first/compact-source"
AUDIT = ASSET/"engine-builds/rep12b-audit-v1/engine"
SOURCES = dict(A=(BASE/"rep12a1-default-v1","rep12a1_default"),
               O96=(BASE/"rep12f-v1","rep12f"), proof=(AUDIT,"rep12b"))
BRANCH = RAW/"native-full"


def replace(text, old, new):
    if text.count(old)!=1:
        raise ValueError(f"Expected one native source anchor {old!r}, found {text.count(old)}")
    return text.replace(old,new)


def collector(body):
    body=replace(body,'if won_stage==1 {break "Boss1Clear".into();}',
                 'if won_stage==1 && job["full_run"]!=true {break "Boss1Clear".into();}')
    body=replace(body,'if job["search"]==true && combat && queued.is_empty(){',
                 'if job["search"]==true && combat && queued.is_empty() && (job["full_run"]!=true || v.run.act==1){')
    body=replace(body,'            if job["infer"]==true {',
                 '            if job["infer"]==true && (v.run.act==1 || job["full_outside"]==true) {')
    packet='                println!("{}",json!({"states":eligible,"cards":ledger.cards,"maps":ledger.maps}));'
    body=replace(body,packet,'''                if job["full_run"]==true {
                    let base_index=physical.iter().position(|&i|i==baseline).unwrap();
                    println!("{}",json!({"states":eligible,"cards":ledger.cards,"maps":ledger.maps,
                        "full_act":v.run.act,"full_step":steps,"full_base":base_index,"full_earned":reward_sum}));
                }else{println!("{}",json!({"states":eligible,"cards":ledger.cards,"maps":ledger.maps}));}''')
    body=replace(body,'        let mut entries = vec![];','        let mut entries = vec![]; let mut full_transitions=vec![];')
    body=replace(body,'        let mut steps = 0;',
                 '        let mut steps = 0; let mut current_act=frame.view().run.act;')
    body=replace(body,'            frame = next; if measured',
                 '''            if job["full_run"]==true && v.run.act!=current_act {
                full_transitions.push(json!([steps,v.run.act,v.run.floor,hp(v),v.run.gold,v.run.deck.len(),v.run.potions,v.run.relics]));
                current_act=v.run.act;
            }
            frame = next; if measured''')
    body=replace(body,'episode["settled"]=Value::Array(settled);','''episode["settled"]=Value::Array(settled);
        if job["full_run"]==true {
            let v=frame.view();
            episode["full"]=json!({"act":v.run.act,"floor":high,"hp":hp(v),"reward":reward_sum,"bosses":bosses,
                "passed":passed,"entries":entries,"interventions":interventions,"act_transitions":full_transitions});
        }''')
    return body


def auditor(body):
    i=body.index("fn audit_worlds(")
    main,text=body[:i],body[i:]
    text=replace(text,'        let mut fingerprint=0u64;',
                 '''        let mut fingerprint=0u64;
        let (mut high,mut last_act,mut reward)=(frame.view().run.floor,frame.view().run.act,0f32);
        let (mut boss_seen,mut boss_pass,mut act_transitions,mut rewards)=(vec![],vec![],vec![],vec![]);
        let full=job["full_run"]==true;''')
    text=replace(text,'                if boss==1 {boss_hp=Some(entry_hp);}', '''                if boss==1 {boss_hp=Some(entry_hp);}
                if full && boss>0 {boss_seen.push(boss);}''')
    text=replace(text,'            let death=driver.environment().outcome()==Some(Outcome::Death);',
                 '''            let death=driver.environment().outcome()==Some(Outcome::Death);
            let victory=driver.environment().outcome()==Some(Outcome::Victory);
            let advance=(after.run.floor-high).max(0);
            high=high.max(after.run.floor);
            if full && after.run.act!=last_act {
                act_transitions.push(json!([step+1,after.run.act,after.run.floor,hp(after),after.run.gold,after.run.deck.len(),after.run.potions,after.run.relics]));
                last_act=after.run.act;
            }
            if full {rewards.push(reward);}
            let mut won=0usize;''')
    text=replace(text,'                if !death && boss==1 {cleared=true;}','''                if !death && boss==1 {cleared=true;}
                if !death && boss>0 {won=boss as usize; if full {boss_pass.push(boss);}}''')
    text=replace(text,'            previous=fight;frame=next;','''            if full {reward+=0.02*advance as f32+[0.,0.5,0.5,1.5,0.][won]+if victory{4.}else{0.};}
            previous=fight;frame=next;''')
    text=replace(text,'        let status=if cleared {"Boss1Clear"} else if driver.environment().outcome()==Some(Outcome::Death) {"Death"} else {"Open"};',
         '''        let status=if full {
            match driver.environment().outcome() {Some(Outcome::Victory)=>"Victory",Some(Outcome::Death)=>"Death",_=>"Open"}
        }else if cleared {"Boss1Clear"} else if driver.environment().outcome()==Some(Outcome::Death) {"Death"} else {"Open"};''')
    text=replace(text,'"discarded":discarded,"hash":fingerprint}));','''"discarded":discarded,"hash":fingerprint}));
        if full {
            let v=frame.view();
            result.last_mut().unwrap()["full"]=json!({"act":v.run.act,"floor":high,"hp":hp(v),"reward":reward,
              "rewards_before":rewards,"bosses":boss_seen,"passed":boss_pass,"act_transitions":act_transitions,
              "inventory":{"deck":v.run.deck.iter().map(|c|(&c.kind,c.level)).collect::<Vec<_>>(),
                           "relics":v.run.relics,"potions":v.run.potions}});
        }''')
    return main+text


def work(name):
    source,bin_name=SOURCES[name]
    root=BRANCH/name
    exe=root/"bin"/(bin_name+".exe")
    receipt=OUT/"run/N6/build"/(name+".json")
    if receipt.exists():
        from night_paths import read
        prior=read(receipt)
        assert sha(exe)==prior["binary"]["sha256"]
        return
    work=root/"engine"
    shutil.copytree(source,work,dirs_exist_ok=True)
    old=source/"src/bin/collect.rs"
    edited=work/"src/bin/collect.rs"
    edited.write_text((auditor if name=="proof" else collector)(old.read_text(encoding="utf8")),encoding="utf8",newline="\n")
    toolroot=REPO.parent/"infra3a-tools"
    rust=next((toolroot/"build-rustup/toolchains").glob("*/bin"))
    target=root/"target"
    env=dict(os.environ,PATH=str(rust)+os.pathsep+os.environ["PATH"],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(toolroot/"build-cargo"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(rust.parent.rglob("*gcc.exe"))))
    subprocess.run([rust/"cargo.exe","--config",toolroot/"local.toml","build","--offline","--release","-j","3",
                    "--features","rep3-probe","--bin",bin_name,"--manifest-path",work/"Cargo.toml"],
                    cwd=REPO,env=env,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    exe.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(target/"release"/exe.name,exe)
    seal(receipt,dict(id=name,base_source=dict(path=old.relative_to(ASSET).as_posix(),sha256=sha(old)),
                     new_source=dict(path=edited.relative_to(ASSET).as_posix(),sha256=sha(edited)),
                     binary=dict(path=exe.relative_to(ASSET).as_posix(),sha256=sha(exe),bytes=exe.stat().st_size)))
    print("Full bridge build",name,flush=True)


if __name__=="__main__":
    args=ArgumentParser()
    args.add_argument("arms",nargs="+",choices=tuple(SOURCES))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(work,args.parse_args().arms))
