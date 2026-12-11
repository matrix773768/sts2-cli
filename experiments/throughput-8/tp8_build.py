"""Build isolated Q collection and independent S replay with exact natural entry."""
from argparse import ArgumentParser
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
import os
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-7.1")))
from tp71_build import ROOT as TP71, once, rewrite, compile_native
from tp6_config import ASSET, FLOOR, POLICY, now, open_pin, pin, read, save

ROOT=ASSET/"experiment-logs/throughput-8"
BASE="1cc6c0c020421392b0ae6a04f10b2bf770b74e24"
CAP=3_000_000_000
START=datetime.fromisoformat("2026-12-11T17:38:13+08:00")
END=START+timedelta(minutes=120)
DISPATCH_END=END-timedelta(minutes=12)
S=ASSET/"experiment-logs/throughput-1/verifier-bound"
Q=TP71/"native-v3/artifact.json"


def collector(text):
    def edit(old,new):
        nonlocal text
        text=once(text,old,new)
    edit('#[path="tp71_meter.rs"] mod tp71;',
         '#[path="tp71_meter.rs"] mod tp71;\n#[path="tp8_search.rs"] mod tp8;')
    edit('let mut tp71_roots = Vec::new();','''let mut tp71_roots = Vec::new();
        let mut tp8_offers = Vec::new();
        let tp8_audit = tp8::audit() && live.is_none() && job["task"]=="A";
        let tp8_arm = tp8::arm();''')
    edit('let mut packets=Vec::new();let mut card_table=CardTable::default();let (mut choices,reference)=if open{','''let ordinary=encounter.is_some_and(|e|matches!(e.1,"Normal"|"Weak"|"Ordinary"));
            let route_first=job["first_ordinary"]==true && task=="A" && ordinary && (v.run.act==1 || (chance_act2 && v.run.act==2));
            let tp8_in_scope=route_first && v.run.act==2 && live.is_none() && !train && sampled.is_none()
                && job["eval"]==true && !job["first_probe"].as_bool().unwrap_or(false)
                && (job["outer_query"]["tp8_first_only"]!=true || steps==0);
            let original_budget=job["transition_limit"].as_u64().unwrap_or(32) as usize;
            let tp8_budget=if tp8_in_scope {tp8::budget(tp8_arm,original_budget)}else{original_budget};
            let tp8_early=tp8_in_scope && tp8_arm==tp8::Arm::EarlyC32 && original_budget==96 && legal>1;
            let mut packets=Vec::new();let mut card_table=CardTable::default();let (mut choices,reference)=if open{''')
    edit('''let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize,
                                  memo.as_mut(),physical.as_mut(),process.as_mut());''','''let out=open_plan(&d,a,f,r,net,&ranked,salt,tp8_budget,
                                  memo.as_mut(),physical.as_mut(),process.as_mut(),tp8_early);
                if out.early_c || tp8_budget!=original_budget {
                    log["tp8_search"]=json!({"budget":tp8_budget,"early_c":out.early_c});
                }''')
    edit('''            let ordinary=encounter.is_some_and(|e|matches!(e.1,"Normal"|"Weak"|"Ordinary"));
            let route_first=job["first_ordinary"]==true && task=="A" && ordinary && (v.run.act==1 || (chance_act2 && v.run.act==2));
            if choices.is_empty()''','''            if choices.is_empty()''')
    edit('''probe,entry_step,encounter.map(|e|e.1),&tape,exchange).await;''',
         '''probe,entry_step,encounter.map(|e|e.1),&tape,exchange,tp8_audit.then_some(&mut tp8_offers)).await;''')
    edit('''run_tape: &[usize], exchange: Option<&Exchange>,
) -> usize {''','''run_tape: &[usize], exchange: Option<&Exchange>, evidence: Option<&mut Vec<Value>>,
) -> usize {''')
    edit('''    let request = json!({"first_offer": {''','''    if let Some(rows)=evidence {
        rows.push(json!({"step":log["step"], "bindings":bindings, "masked":public.masked}));
    }
    let request = json!({"first_offer": {''')
    edit('''        if tp71_profile { episode["tp71_root_trace"]=json!(tp71_roots); }''','''        if tp71_profile { episode["tp71_root_trace"]=json!(tp71_roots); }
        if tp8_audit { episode["tp8_offers"]=json!(tp8_offers); }''')
    edit('stops:std::collections::BTreeMap<&\'static str,usize>, reference_stop:&\'static str,',
         'stops:std::collections::BTreeMap<&\'static str,usize>, reference_stop:&\'static str, early_c:bool,')
    edit('mut process:Option<&mut tp71::SearchTrace>)->OpenMenu{',
         'mut process:Option<&mut tp71::SearchTrace>, early_c:bool)->OpenMenu{')
    edit('''                    let order=open_scores(after.view(),a,f,r,net,&mut actor,memo.as_deref_mut());''','''                    if early_c && out.transitions==32 {
                        let _checkpoint=perf21::span("tp8_checkpoint_ns");
                        if !reference && tp8::checkpoint(true,out.transitions,out.choices.len(),out.reference_stop)
                            && !after.view().menu.is_empty() {
                            out.early_c=true; stop="early_c_checkpoint"; break;
                        }
                    }
                    let order=open_scores(after.view(),a,f,r,net,&mut actor,memo.as_deref_mut());''')
    edit('''    }
    out.frontier_pending+=queue.iter()''','''        if early_c && out.transitions==32 && !out.early_c && !queue.is_empty() {
            let _checkpoint=perf21::span("tp8_checkpoint_ns");
            out.early_c=tp8::checkpoint(true,out.transitions,out.choices.len(),out.reference_stop);
        }
        if out.early_c {break;}
    }
    out.frontier_pending+=queue.iter()''')
    return text


def natural(text, mode):
    common=(HERE/"tp8_natural.rs").read_text(encoding="utf8")
    if mode=="collector":
        anchor='''    let original=driver.environment();
    let mut env=original.clone();'''
        stage='''    if q["tp8_natural"] == true {
        let root=tp8_natural_root(&driver,&frame,q)?;
        let (driver,_,root)=tp8_resume_root(driver,frame,root,q)?;
        let (driver,frame)=replay(driver,prefix)?;
        return Ok((driver,frame,root));
    }
'''
        final='''    let (driver,frame)=replay(driver,prefix)?;
    Ok((driver,frame,root))'''
    else:
        anchor='''    let initialize = crate::perf21_clock::span("entrance_initialize_ns");'''
        stage='''    if q["tp8_natural"] == true {
        let root=tp8_natural_root(&driver,&frame,q)?;
        let (driver,_,root)=tp8_resume_root(driver,frame,root,q)?;
        let (driver,frame)=perf21_replay_battle(driver,prefix)?;
        return Ok((driver,frame,root));
    }
'''
        final='''    let (driver,frame)=perf21_replay_battle(driver,prefix)?;
    Ok((driver,frame,root))'''
    text=once(text,anchor,stage+anchor)
    return once(text,final,'    let (driver,_,root)=tp8_resume_root(driver,start,root,q)?;\n'+final)+"\n"+common


def build(mode,name):
    assert shutil.disk_usage(ASSET).free>=FLOOR+CAP
    q=read(Q)
    prior=HERE.with_name("throughput-7.1")
    upstream=read(prior/"archive.json")
    if mode=="collector":
        index=prior/"external-index.json.gz"
        assert sha256(index.read_bytes()).hexdigest()==upstream["index"]
        assert pin(Q) in read(index)
        open_pin(q["binary"])
        for ref in q["source"]:
            open_pin(ref)
        parent=pin(Q)
        tree=Q.parent/"source"
        old="rep_tp71_pool"
        name_bin="rep_tp8_pool"
    else:
        frozen=read(S/"artifact.json")
        assert frozen["binary"] in upstream["upstream"]
        for ref in (frozen["binary"],*frozen["source"]):
            open_pin(ref)
        parent=pin(S/"artifact.json")
        tree=S/"source"
        old="rep_tp1_full_bound"
        name_bin="rep_tp8_proof"
    dest=ROOT/name
    dest.mkdir(parents=True,exist_ok=False)
    save(dest/"build-start.json",dict(name=name,mode=mode,upstream=parent,pid=os.getpid(),start=now().isoformat()))
    source=dest/"source"
    source_pins=[pin(f) for f in sorted(tree.rglob("*")) if f.is_file()]
    shutil.copytree(tree,source)
    rewrite(source/"Cargo.toml",lambda text:once(text,f'name="{old}"',f'name="{name_bin}"'))
    rewrite(source/"src/outer_build.rs",lambda text:natural(text,mode))
    if mode=="collector":
        rewrite(source/"src/bin/collect.rs",collector)
        shutil.copyfile(HERE/"tp8_search.rs",source/"src/bin/tp8_search.rs")
    built=compile_native(source/"Cargo.toml",name_bin,4,ROOT/"cargo-target")
    binary=dest/built.name
    shutil.copyfile(built,binary)
    save(dest/"artifact.json",dict(mode=mode,binary=pin(binary),parent=parent,source_parent=source_pins,
            finished=now().isoformat(),policy=sha256(POLICY.read_bytes()).hexdigest(),
            source=[pin(f) for f in sorted(source.rglob("*")) if f.is_file()]))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("collector","proof"))
    cli.add_argument("name")
    args=cli.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    build(args.mode,args.name)
