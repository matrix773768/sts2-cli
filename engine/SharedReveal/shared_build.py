"""Build the optional R RPC on the fingerprinted SEARCH-0 compact source."""
import os
import shutil
import subprocess
import sys

from shared_paths import ASSET, BUILD, OUT, PREV, REPO, open_pin, pin, read, save, sha


def replace(t, anchor, content):
    assert t.count(anchor)==1,anchor
    return t.replace(anchor,content)


def patch(t):
    anchor='            if choices.len()>=2{\n                #[derive(serde::Serialize)]'
    t=replace(t,anchor,'''            let r_gate=job["s1_release"]==true && !reference && choices.len()>=2;
            let r_public=(r_gate || job["s1_input"]==true).then(||s1_context(v,&p,baseline,&log["prefixes"]));
            if job["s1_input"]==true{log["s1_context"]=json!(r_public);}
            if choices.len()>=2{
                #[derive(serde::Serialize)]''')
    t=replace(t,"future_packets:&'a [Value]} let query=Query",'''future_packets:&'a [Value],#[serde(skip_serializing_if="Option::is_none")] r_context:Option<&'a Value>} let query=Query''')
    t=replace(t,'score_only:!reference,future_packets:&packets};','score_only:!reference,future_packets:&packets,r_context:if r_gate{r_public.as_ref()}else{None}};')
    t=replace(t,'''                let chosen:usize=line.trim().parse().unwrap();
                if reference && choices.len()>=2''','''                let answer:usize=line.trim().parse().unwrap();
                let release=r_gate && answer>=choices.len();
                let chosen=if release{answer-choices.len()}else{answer};
                assert!(chosen<choices.len());
                if (reference || release) && choices.len()>=2''')
    t=replace(t,'''expected=choices[chosen]["end"].clone();card_table.expand(&mut expected);log["chosen"]=json!(chosen);}else{log["score_only"]=json!(chosen);}''','''
                expected=choices[chosen]["end"].clone();card_table.expand(&mut expected);
                if release {log["released"]=json!(chosen);log["score_only"]=json!(answer);} else {log["chosen"]=json!(chosen);}
            }else{log["score_only"]=json!(chosen);}''')
    t=replace(t,"fn audit_binding(v:View,n:usize)->Value{",'''fn s1_context(v:View,p:&Packed,baseline:usize,prefixes:&Value)->Value{
    let mut actions=Vec::new();
    for (native, a) in v.menu.iter().enumerate(){
        if v.masked==Some(native){continue}
        let (hand,potion,target)=match a {
            PlayCard{hand_idx,target}=>(Some(*hand_idx),None,*target),
            DrinkPotion{potion_slot,target}=>(None,Some(*potion_slot),*target),
            _=>(None,None,None),
        };
        let mut known=[None;11];
        if let Some(i)=p.actions.iter().position(|row| row[2] as usize==native){
            let len=p.groups.len()+i;
            let start=if len==0{0}else{p.ends[len-1] as usize};
            let stop=p.ends[len] as usize;
            for j in start..stop{
                let id=p.ids[j];
                if (13995..14006).contains(&id){known[(id-13995) as usize]=Some(((p.weights[j]-1.)*16.).round() as i32);}
            }
        }
        let event=prefixes.as_array().and_then(|items|items.iter().find(|z|
            z["reveal_action"].as_u64()==Some(native as u64) &&
            z["prefix"].as_array().is_some_and(|p|p.is_empty()))).and_then(|z|z["event"].as_str());
        actions.push(json!({"native":native,"binding":audit_binding(v,native),
                            "hand_slot":hand,"potion_slot":potion,"target":target,"preview":known,"event":event}));
    }
    json!({"board":v.combat,"actions":actions,"actor":baseline})
}
fn audit_binding(v:View,n:usize)->Value{''')
    return t


def build(fixture=False):
    predecessor=read(PREV/"build.json")
    original=open_pin(predecessor["patched"]["src/bin/collect.rs"])
    frozen_root=original.parents[2]
    work=BUILD/("fixture-source" if fixture else "source")
    if not work.exists(): shutil.copytree(frozen_root,work)
    source=work/"src/bin/collect.rs"
    code=patch(original.read_text("utf8"))
    if fixture:
        marker='        if let Some(variant)=job["practice_build"].as_u64(){'
        code=replace(code,marker,'''        if let Some(energy)=job["s1_fixture"].as_i64(){
            assert!(practice && !train);
            let mut env=d.environment().clone();
            spire_engine::rep3_witness::s1_native_hand(&mut env,energy as i32);
            d=Driver::from_environment(env);frame=d.observe();
        }
'''+marker)
        witness=work/"src/rep3_witness.rs"
        base=(frozen_root/"src/rep3_witness.rs").read_text("utf8")
        witness.write_bytes((base+'''
pub fn s1_native_hand(env:&mut environment::Environment,energy:i32){
    use sts2_core::cards::CardId::*;
    let state=env.rm.combat.as_mut().unwrap();
    for (i,&uid) in state.player.hand.iter().take(3).enumerate(){
        let id=[ShrugItOff,Skim,BattleTrance][i];
        let mut card=sts2_content::cards::v0111::card_pod_for(id,i==1,state.game_version).unwrap();
        card.uid=uid;
        state.cards[uid.0.get() as usize-1]=card;
    }
    state.player.energy=energy;
}
''').encode())
    source.write_bytes(code.encode())
    tools=REPO.parent/"infra3a-tools"
    bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    target=BUILD/("fixture-target" if fixture else "target")
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],
             CARGO_TARGET_DIR=str(target),CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--locked","--release",
                    "-j","12","--features","rep3-probe","--bin","rep12f","--manifest-path",work/"Cargo.toml"],
                   env=env,check=True)
    save(OUT/("fixture-build.json" if fixture else "build.json"),dict(binary=pin(target/"release/rep12f.exe"),source=pin(source),
                              predecessor=predecessor["patched"]["src/bin/collect.rs"]))


if __name__=="__main__":
    build(sys.argv[1:]==["fixture"])
