"""Isolated additions to the two sealed RP1 targets. No writes to a prior tree."""
from cradle import *
from rl_backend import compile_native,once

CHAIN=r"""
thread_local! {
    static RP2: std::cell::Cell<Option<(u64,u64)>> = const { std::cell::Cell::new(None) };
}
pub fn rp2_arm(j:&Value) {
    let setup=j.get("rp2_draw").map(|v| (v[0].as_u64().unwrap(),v[1].as_u64().unwrap()));
    RP2.with(|r|r.set(setup));
}
pub fn rp2_fork(env:&mut Environment,floor:u64) {
    RP2.with(|r| if let Some((origin,key))=r.get() {
        if origin==floor {
            let rs=&mut env.rm.run_state;
            assert_eq!(rs.act_index,3);
            assert!(rs.current_act_map.as_ref().unwrap().second_boss.is_some());
            rs.rng=RunRngSet::new_for(rs.game_version,key);
        }
    });
}
"""
# The frame is checked before replacing the unseen stream. No reinitialization of the map,
# combat, deck, upgrades or counters. A later floor in the same run cannot reuse the fork.
GATE=r"""if before.combat.is_none() && before.run.act==3 && before.run.phase=="MapChoice" &&
            matches!(a, RunAction::Move {..}) {
            crate::outer_build::rp2_fork(&mut self.env,before.run.floor as u64);
        }
        self.env.apply_public_action(a, before.combat.as_ref())?;"""
ARM='for job in jobs.as_array().unwrap() {'
REPLAY='''if jobs[0]["act2_replay"].is_array() {
        let result: Vec<_> = jobs.as_array().unwrap().iter().map(|job| {
            spire_engine::outer_build::rp2_arm(job);
            act2_evidence::replay(job["seed"].as_u64().unwrap() as u32,
                                  job["act2_replay"].as_array().unwrap())}).collect();
        fs::write(work.join("episodes.json"), serde_json::to_vec(&result).unwrap()).unwrap();
        return;
    }
    '''


def build(version,which):
    check()
    verify_backend()
    root=JOB/version
    source=OLD/"stage1"
    prior=read(ONE/"results/source/stage1/backend.json")
    assert prior==read(source/"backend.json")
    assert which in ("proof","live")
    assert not (root/(which+".json")).exists()
    for key in ("proof","live"):
        for f in prior[key]["files"]+[prior[key]["binary"],prior[key]["cargo"]]:
            open_pin(f)
    folder="source" if which=="live" else "proof-source"
    tree=root/folder
    if not tree.exists():
        shutil.copytree(source/folder,tree)
    changed=[]
    def patch(name,text):
        p=tree/"src"/name
        p.write_bytes(text.encode())
        changed.append(pin(p))
    def old(name):
        return (source/folder/"src"/name).read_text("utf8")
    patch("outer_build.rs",old("outer_build.rs")+CHAIN)
    patch("entity_input/frame.rs",once(old("entity_input/frame.rs"),
        'self.env.apply_public_action(a, before.combat.as_ref())?;',GATE))
    collect=once(old("bin/collect.rs"),ARM,ARM+' spire_engine::outer_build::rp2_arm(job);')
    if which=="proof":
        target="rep22_act2_proof"
        patch("bin/act2_tape.rs",once(old("bin/act2_tape.rs"),ARM,ARM+' spire_engine::outer_build::rp2_arm(job);'))
        parent=source/"source/src"
        evidence=(parent/"bin/act2_evidence.rs").read_text("utf8")
        evidence=evidence[:evidence.index("// Included in")]+evidence[evidence.index("fn view(d:"):evidence.index("// Only immediate")]
        stamp=(parent/"outer_value.rs").read_text("utf8").split("pub fn act2_rng_stamp",1)[1]
        patch("outer_value.rs",old("outer_value.rs")+'\npub fn act2_rng_stamp'+stamp)
        patch("bin/act2_evidence.rs",evidence)
        anchor='if jobs[0]["future_replay"]==true'
        collect=once(collect,anchor,REPLAY+anchor)+'\n#[path="act2_evidence.rs"] mod act2_evidence;\n'
    else:
        from rp_finish_guard import live
        target="rep_tp8_pool"
        start=collect.index('if jobs[0]["act2_replay"].is_array()')
        collect=live(collect[:start]+REPLAY+collect[collect.index('if jobs[0]["future_replay"]==true',start):])
    patch("bin/collect.rs",collect)
    binary=compile_native(tree/"Cargo.toml",target,6,JOB/("target-"+which))
    check()
    dst=root/binary.name
    assert not dst.exists()
    shutil.copyfile(binary,dst)
    save(root/(which+".json"),dict(binary=pin(dst),files=changed,base=pin(source/"backend.json"),
         patch=sha(HERE/"rp_forge.py"),cargo=pin(tree/"Cargo.lock")))
    print(which,pin(dst),flush=True)


def seal(version):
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
    which,version=sys.argv[1:]
    if which=="seal":
        seal(version)
    else:
        build(version,which)
