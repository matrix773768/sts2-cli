"""Post-hoc observer. Native frame before/after each actual action. No policy callback."""
from cradle import *
from rp_run import *
from rp_compile import modify,compile_native


def observer(version):
    check()
    verify_backend()
    home=JOB/"observer"/version
    tree=home/"source"
    shutil.copytree(JOB/VERSION/"source",tree)
    file=modify(tree/"src/bin/act2_evidence.rs",[
        ("let mut trail=vec![];", "let mut actions=vec![]; let mut trail=vec![];"),
        ("let changed = before != native.environment().encounter()", '''if let (Some(b),Some((enc,_,stage)))=(frame.view().combat,before) {
            if stage >= 3 {
                let act=frame.view().menu[legal];
                let played=match act {
                    RunAction::PlayCard{hand_idx,..} => b.hand.get(hand_idx as usize),
                    _ => None
                };
                let after=next.view().combat.map(|x|json!([x.round,x.hp,x.block,x.enemies]));
                actions.push(json!({"step":index,"enemy":enc,"stage":stage,"round":b.round,
                    "hero":b.hp,"block":b.block,"enemies":b.enemies,"card":played,"after":after,
                    "hand":b.hand.iter().map(|c|(&c.kind,c.level)).collect::<Vec<_>>(),
                    "action":format!("{act:?}"),"id":raw}));
            }
        }
        let changed = before != native.environment().encounter()'''),
        ('json!({"rr_legal":legal,','json!({"actions":actions,"rr_legal":legal,')])
    binary=compile_native(tree/"Cargo.toml","rep_tp8_pool",3,JOB/"target-live")
    out=home/binary.name
    shutil.copyfile(binary,out)
    print(put(home/"binary.json",dict(source=file,observer=pin(out),code=sha(HERE/"rp_actions.py"),
        parent=pin(JOB/VERSION/"backend.json"))))


def trace(version,tag,sources):
    check()
    verify_backend()
    backend=JOB/"observer"/version/"binary.json"
    p=BoundaryReplay(open_pin(read(backend)["observer"]),True)
    h=JOB/"observer"/version/tag
    records=[]
    try:
        for i,src in enumerate(sources):
            r=read(JOB/src)
            w=r["world"]
            assert r["verified"]
            data,=p.check([dict(seed=r["seed"],act2_replay=w["tape"])])
            assert data["end"]==w["ov_end"] and data["victory"]==(w["status"]=="Victory")
            assert data["rp_stamps"]==[[a["step"],a["rp_rng"]] for a in w["rows"]]
            actions=data["actions"]
            assert [[a["step"],a["id"],a["action"]] for a in actions]==[
                a for f in w["settled"] if f["boss"]>=3 for a in f["actions"]]
            ref=put(h/f"{i}.json.gz",actions)
            records.append(dict(source=pin(JOB/src),data=ref,status=w["status"],seed=r["seed"]))
            print(i,len(actions),[(x["step"],x["card"]["kind"],x["card"]["level"]) for x in actions
                  if x["card"] and x["card"]["kind"] in ("Uppercut","Bash","Taunt","Dismantle")],flush=True)
        print(put(h/"records.json",dict(items=records,binary=pin(backend))))
    finally:
        p.close()


if __name__=="__main__":
    if sys.argv[1]=="build":
        observer(sys.argv[2])
    else:
        trace(sys.argv[1],sys.argv[2],sys.argv[3:])
