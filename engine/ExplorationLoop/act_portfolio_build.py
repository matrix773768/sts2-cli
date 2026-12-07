"""Add only native public room and entry identity to the accepted compact collector."""
import os
import shutil
import subprocess

from act_portfolio_paths import ASSET, OUT, RAW, REPO, checked, pin, read, save

SRC=ASSET/"engine-builds/infra-fast-1/first/compact-source/rep12f-v1"
PRE="652aaebca79f91214e515dbcb0a4bfbbb8f4917775ec0e94b5fee279a3f26472"


def replace(code,old,new):
    if code.count(old)!=1:
        raise ValueError(f"native anchor count must equal one: {old}")
    return code.replace(old,new)


def edit(code):
    code=replace(code,"let mut observation_tags=vec![];", "let mut act1_rooms=vec![]; let mut observation_tags=vec![];")
    code=replace(code,"                entry_step=steps; deck=v.run.deck.iter().map(|c|ledger.card(c)).collect();",
                 """                if job["room_dispatch"]==true {
                    let battle=v.combat.unwrap();
                    act1_rooms.push(json!({"step":steps,"floor":v.run.floor,"enc":id,"room":room,
                        "boss":b,"pending_choice":battle.choice.is_some(),"hand":battle.hand.len()}));
                }
                entry_step=steps; deck=v.run.deck.iter().map(|c|ledger.card(c)).collect();""")
    code=replace(code,'let mut log=json!({"step":steps,"turn":b.round,"legal":legal,"deck_size":v.run.deck.len()});',
                 '''let public_room=encounter.map(|(_,room,_)|room).unwrap_or("Unknown");
            let mut log=json!({"step":steps,"turn":b.round,"legal":legal,"deck_size":v.run.deck.len()});
            if job["room_dispatch"]==true {log["act1_room"]=json!(public_room);log["act1_entry"]=json!(entry_step);}''')
    code=replace(code,'''deck:D,score_only:bool,future_packets:&'a [Value]} let query=Query{c_menu:&choices''',
                 '''deck:D,score_only:bool,future_packets:&'a [Value],act1_room:&'a str,act1_entry:usize} let query=Query{c_menu:&choices''')
    code=replace(code,'score_only:!reference,future_packets:&packets}; println!',
                 'score_only:!reference,future_packets:&packets,act1_room:public_room,act1_entry:entry_step}; println!')
    code=replace(code,'episode["settled"]=Value::Array(settled);',
                 'episode["settled"]=Value::Array(settled); if job["room_dispatch"]==true {episode["act1_rooms"]=Value::Array(act1_rooms);}')
    return code


def run():
    receipt=OUT/"build.json"
    if receipt.exists():
        checked(read(receipt)["binary"])
        return
    original=SRC/"src/bin/collect.rs"
    ref=pin(original)
    assert ref["sha256"]==PRE
    home=RAW/"bridge"
    root=home/"engine"
    shutil.copytree(SRC,root,dirs_exist_ok=True)
    destination=root/"src/bin/collect.rs"
    destination.write_text(edit(original.read_text(encoding="utf8")),encoding="utf8",newline="\n")
    tools=REPO.parent/"infra3a-tools"
    bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    linker=next(bins.parent.rglob("*gcc.exe"))
    target=home/"target"
    config=tools/"local.toml"
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/"build-cargo"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    subprocess.run([bins/"cargo.exe","--config",config,"build","--offline","--release","-j","10","--features","rep3-probe",
                    "--bin","rep12f","--manifest-path",root/"Cargo.toml"],cwd=REPO,env=env,check=True,
                    creationflags=subprocess.CREATE_NO_WINDOW)
    exe=home/"act1-room.exe"
    shutil.copyfile(target/"release/rep12f.exe",exe)
    save(receipt,dict(base=ref,modified=pin(destination),binary=pin(exe),
                      scope="native public room/entry transport and entry diagnostics"))
    print("5C native room bridge",pin(exe)["sha256"],flush=True)


if __name__=="__main__":
    run()
