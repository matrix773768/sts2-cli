"""Optional B-only native reply, built only after the development gate passes."""
import os
import shutil
import subprocess

from chance_build import change
from chance_paths import BUILD, OUT, REPO, open_pin, pin, read, save, sha


def bridge(text):
    old='''#[derive(serde::Serialize)] struct Query<'a,D:serde::Serialize> {c_menu:&'a [Value],fast1_cards:&'a [Value],deck:D,score_only:bool,future_packets:&'a [Value]} let query=Query{c_menu:&choices,fast1_cards:&card_table.rows,deck:&v.run.deck,score_only:!reference,future_packets:&packets};'''
    new='''#[derive(serde::Serialize)]
                struct Query<'a,D:serde::Serialize> {
                    c_menu:&'a [Value], fast1_cards:&'a [Value], deck:D, score_only:bool,
                    future_packets:&'a [Value],
                    #[serde(skip_serializing_if="Option::is_none")]
                    chance_root:Option<Value>,
                }
                let allowed = job["chance_online"]==true && practice && sampled.is_none() &&
                    !reference && matches!(log["stats"]["reference_stop"].as_str(),Some("unknown_draw"|"mechanism_rng"));
                let chance_root = allowed.then(|| {
                    let tape = decisions.iter().map(|row:&Value|row[1].as_u64().unwrap()).collect::<Vec<_>>();
                    json!({"tape":tape,"actor":baseline,"board":v.combat,"masked":v.masked})
                });
                let query=Query{c_menu:&choices,fast1_cards:&card_table.rows,deck:&v.run.deck,
                    score_only:!reference,future_packets:&packets,chance_root};'''
    text=change(text,old,new)
    old='''                let chosen:usize=line.trim().parse().unwrap();
                if reference && choices.len()>=2 {queued=choices[chosen]["actions"].as_array().unwrap().iter().map(|x|x.as_u64().unwrap() as usize).collect();
                expected=choices[chosen]["end"].clone();card_table.expand(&mut expected);log["chosen"]=json!(chosen);}else{log["score_only"]=json!(chosen);}'''
    new='''                let reply:usize=line.trim().parse().unwrap();
                let forced = reply >= choices.len();
                assert!(!forced || (allowed && reply < 2*choices.len()));
                let chosen = if forced {reply-choices.len()} else {reply};
                if reference || forced {
                    queued = choices[chosen]["actions"].as_array().unwrap().iter()
                        .map(|x| x.as_u64().unwrap() as usize).collect();
                    expected = choices[chosen]["end"].clone();
                    card_table.expand(&mut expected);
                }
                if reference { log["chosen"]=json!(chosen); }
                else { log["score_only"]=json!(reply); }
                if forced { log["chance_override"]=json!(chosen); }'''
    return change(text,old,new)


def build():
    gate=OUT/"online-gate.json"
    assert read(gate)["passed"]
    frozen=read(OUT/"build.json")["research"]
    for source in frozen["sources"]:
        open_pin(source)
    open_pin(frozen["binary"])
    dest=BUILD/"online"
    shutil.copytree(BUILD/"research",dest)
    collector=dest/"src/bin/collect.rs"
    collector.write_bytes(bridge(collector.read_text("utf8")).encode())
    cargo=dest/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep12f"', 'name="rep18_online"').encode())
    tools=REPO.parent/"infra3a-tools"
    bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    target=BUILD/"target"
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],
             CARGO_TARGET_DIR=str(target),CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--locked","--release","-j","6",
                    "--features","rep3-probe","--bin","rep18_online","--manifest-path",cargo],env=env,check=True)
    save(OUT/"online-build.json",dict(binary=pin(target/"release/rep18_online.exe"),collector=pin(collector),
                                      development_gate=sha(gate),parent=frozen["binary"]))


if __name__=="__main__":
    build()
