"""Create opt-in research binaries in separate fresh targets. No writes to prior source trees."""
from domain5 import *
from rl_backend import compile_native,once
from hashlib import sha256

# Both collectors derive the sole boss from a checked regional definition. Actual
# movement is NEVER replaced when measuring a chain. Only standardized assays use this.
CONTEXT=r'''
    let assay=q["rp5_single"]==true;
    if assay {
        if requested_act!=3 || q["act2_standard"]!=true || q["rr_last"]==true ||
           frame.view().run.phase!="MapChoice" || rs.awaiting_second_boss() || rs.at_second_boss_point()
           || !matches!(enc.id,"AEONGLASS_BOSS"|"QUEEN_BOSS"|"TEST_SUBJECT_BOSS")
           || !matches!(enc.tier, EncounterTier::Boss) || !q["rp5_no_manual"].is_boolean() {
            return Err("rp5_invalid_assay_context");
        }
        if q["rp5_no_manual"]==true {
            for i in (0..rs.potions.len()).rev() {
                if rs.potions[i]!=sts2_core::potions::PotionKind::FairyInABottle {
                    rs.remove_potion_from_belt(i);
                }
            }
        }
    }
'''
# Keep the two records distinct until the native initializer has consumed the first.
BIND=r'''if assay {
                if gen.second_boss_id==Some(enc.id) {gen.second_boss_id=Some(gen.boss_id);}
                gen.boss_id=enc.id;
            } else if requested_act==3 && q["rr_last"]==true {'''
STAMP=r'''
    if assay {
        if root["rr_stage"]!=3 || root["encounter"]!=q["enc"] {return Err("rp5_unbound");}
        root["rp5"]=json!({"roster":driver.environment().diagnostic_enemies(),
            "protocol":"glory-first-v1","no_manual":q["rp5_no_manual"],"key":key});
    }
'''
# The verifier can return a post hoc trace on explicit request only. No trace is
# visible to the policy. Store both the compact inventory and the true combat belt.
TRACE=r'''
        if diag {
            let v=frame.view();
            if let (Some(b),Some((name,_,stage)))=(v.combat,before) {
                if stage>=3 {
                    let draw=b.bag.iter().map(|t|t.1).sum::<usize>()+b.top.len()+b.bottom.len();
                    let play=match v.menu[legal] {
                        RunAction::PlayCard{hand_idx,..}=>Some((&b.hand[hand_idx].kind,b.hand[hand_idx].level)),
                        _=>None
                    };
                    events.push(json!({"step":index,"boss":stage,"enemy":name,"round":b.round,"hp":b.hp,
                       "block":b.block,"energy":b.energy,"belt":b.potions,"slots":b.potion_slots,"powers":b.powers,
                       "draw":draw,"hand":b.hand.len(),"grave":b.discard.len(),"exhaust":b.exhaust.len(),
                       "action":format!("{:?}",v.menu[legal]),"id":raw,"card":play,
                       "units":native.environment().diagnostic_enemies(),"ai":native.environment().diagnostic_ai()}));
                    if prior_stage!=stage {
                        openings.push(json!({"step":index,"boss":stage,"enemy":name,"board":b,
                             "inventory":spire_engine::outer_build::inventory(native.environment(),&frame)}));
                        prior_stage=stage;
                    }
                }
            } else if v.combat.is_none() {
                maps.push(json!({"step":index,"phase":v.run.phase,"map":if v.run.phase=="MapChoice" {json!(v.run.map)}else{Value::Null},
                    "act":v.run.act,"route":v.run.route,"moves":v.offers.map_moves.iter().map(|m|m.1).collect::<Vec<_>>()}));
            }
        }
'''


def assay(code,which):
    a='    let start_hp=match q["hp"].as_str() {'
    code=once(code,a,CONTEXT+a)
    code=once(code,'if requested_act==3 && q["rr_last"]==true {',BIND)
    a="    drop(initialize);" if which=="proof" else "    let (driver,_,root)=tp8_resume_root(driver,start,root,q)?;"
    return once(code,a,STAMP+a)


def trace(code):
    code=once(code,'pub fn replay(seed: u32, tape: &[Value]) -> Value {',
        '''pub fn replay(seed: u32, tape: &[Value], diag:bool) -> Value {
    let mut events=vec![]; let mut maps=vec![]; let mut openings=vec![]; let mut prior_stage=0;''')
    code=once(code,"        let old_floor = frame.view().run.floor;",TRACE+"        let old_floor = frame.view().run.floor;")
    code=once(code,'json!({"rr_legal":legal,','json!({"rp5_trace":events,"rp5_map":maps,"rp5_opens":openings,"rr_legal":legal,')
    return code


def fingerprint(tree):
    rows={str(p.relative_to(tree).as_posix()):sha(p) for p in sorted(tree.rglob("*")) if p.is_file()}
    return dict(files=rows,digest=sig(rows))


def build(which,version):
    gate(2500000000)
    verify_backend()
    spec=sealed()
    assert which in ("live","proof") and version.isalnum() and version.startswith("stage5")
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
    def patch(name,fn):
        path=tree/"src"/name
        value=fn((source/"src"/name).read_text("utf8"))
        path.write_bytes(value.encode())
    patch("outer_build.rs",lambda code:assay(code,which))
    if which=="proof":
        patch("bin/collect.rs",lambda code:once(code,'job["act2_replay"].as_array().unwrap())}).collect();',
            'job["act2_replay"].as_array().unwrap(),job["rp5_trace"]==true)}).collect();'))
        patch("bin/act2_evidence.rs",trace)
    after=fingerprint(tree)
    for k,h in after["files"].items():
        if orig["files"].get(k)!=h:
            assert k in ("src/outer_build.rs","src/bin/collect.rs","src/bin/act2_evidence.rs")
    name="rep22_act2_proof" if which=="proof" else "rep_tp8_pool"
    print("build",version,which,orig["digest"],after["digest"],flush=True)
    exe=compile_native(tree/"Cargo.toml",name,5,JOB/("target-"+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(tree)==after
    shutil.copyfile(exe,out)
    save(root/(which+".json"),dict(binary=pin(out),base=spec[which]["binary"],
         input=orig,output=after,cargo=pin(tree/"Cargo.lock"),patch=sha(HERE/"rp_native5.py")))
    print(pin(out),flush=True)


def seal(version):
    root=JOB/version
    assert version.startswith("stage5") and not (root/"backend.json").exists()
    a,b=[read(root/(k+".json")) for k in ("live","proof")]
    for x,folder in zip([a,b],["source","proof-source"]):
        assert x["output"]==fingerprint(root/folder)
        open_pin(x["binary"])
    save(root/"backend.json",dict(collector=a["binary"],proof3=b["binary"],live=a,proof=b))
    print(pin(root/"backend.json"),flush=True)


if __name__=="__main__":
    mode,name=sys.argv[1:]
    if mode=="seal":
        seal(name)
    else:
        build(mode,name)
