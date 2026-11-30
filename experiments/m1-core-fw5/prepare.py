"""Assemble a new FW5 build from the protected FW4A source tree."""
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
WORLD=HERE.parents[2]
def prepare():
    build=WORLD/'fw5-build'
    build.mkdir(exist_ok=True)
    src=WORLD/'fw4a-build'
    for name in ('Cargo.toml','Cargo.lock','crates','spire-engine'):
        dst=build/name
        if not dst.exists():
            if (src/name).is_dir(): shutil.copytree(src/name,dst)
            else: shutil.copyfile(src/name,dst)
    lib=build/'spire-engine/src'
    shutil.copyfile(HERE/'setup.rs',lib/'setup.rs')
    shutil.copyfile(HERE/'accept.rs',lib/'bin/fw5_accept.rs')
    shutil.copyfile(HERE/'rules.rs',lib/'bin/fw5_rules.rs')
    (lib/'environment.rs').write_text((src/'spire-engine/src/environment.rs').read_text()+ '\n'+(HERE/'environment.inc.rs').read_text(),encoding='utf8')
    (lib/'lib.rs').write_text((src/'spire-engine/src/lib.rs').read_text().replace('ironclad-a0','ironclad-a10'),encoding='utf8')
    s=(HERE.parent/'m1-core-fw4a/fw4a.rs').read_text()
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    edit('let mut env=Environment::new(job.seed);','assert!(matches!(job.task.as_str(),"A"|"C"));\n    let mut env=Environment::new(job.seed);')
    edit('let mut boss=false;', '''let mut stage=0u8;
    let mut tier=String::new();
    let mut enc="";
    let mut turn=0;
    let mut entry_hp=0;
    let mut used=0;
    let mut fight_steps=0usize;
    let mut fights=vec![];
    let mut skips=vec![];
    let mut skip_resources=vec![];
    let mut components=[0f32;5];
    let mut skip_rng=StdRng::seed_from_u64(job.rng ^ 0x741bbd5);
    let mut rest_picks=Vec::new();''')
    start=s.index('            let room=o.run.route')
    end=s.index('        }',start)
    s=s[:start]+'''            let (id,class,b)=env.encounter().unwrap_or(("unknown","Special",0));
            enc=id; tier=class.into(); stage=b; entry_hp=o.combat.as_ref().unwrap().hp;
            used=0; fight_steps=0; turn=o.combat.as_ref().unwrap().turn;
            if stage>0 {boss_seen.push(stage);}
            roots.push(json!([acts.len(),o.run.floor,o.run.act,class,b,id]));
'''+s[end:]
    edit('let native_action=bindings[idx];','''let native_action=bindings[idx];
        if o.run.phase=="RestSite" {rest_picks.push(o.menu[idx].clone());}
        if combat {fight_steps+=1; used+=usize::from(o.menu[idx].starts_with("DrinkPotion"));}''')
    edit('let next=env.observe();','''let mut next=env.observe();
        if practice && !combat && next.combat.is_some() {
            if let Some((id,class,0))=env.encounter() {
                let base=match class {"Weak"=>6.,"Normal"=>15.,"Elite"=>30.,_=>0.};
                if base>0. {
                    let loss=(base*skip_rng.gen_range(0.7f32..=1.3)).round() as i32;
                    if let Some((hp,post,win))=env.finish_surrogate(loss) {
                        skips.push(json!([next.run.act,class,id,loss,hp,post,win]));
                        let after=env.observe();
                        skip_resources.push(json!([next.run.max_hp,after.run.max_hp,next.run.deck.len(),after.run.deck.len(),next.run.potions.len(),after.run.potions.len(),next.run.gold,after.run.gold,after.run.phase]));
                        next=after;
                    }
                }
            }
        }''')
    a=s.index('        let battle_won=')
    b=s.index('        if train {',a)
    s=s[:a]+'''        let ended=combat && o.combat.is_none();
        let battle_won=ended && !matches!(env.outcome(),Some(Outcome::Death));
        won+=usize::from(battle_won);
        let mut reward=0f32;
        if o.run.floor>high_floor {
            reward=0.0005*(o.run.floor-high_floor) as f32;
            components[0]+=reward;high_floor=o.run.floor;
        }
        if ended {
            let mut d=0f32; let mut t=0;
            if stage>0 {
                let (hp,max,last)=env.boss_progress(enc);
                if max>0 {d=(1.-hp as f32/max as f32).clamp(0.,1.);}
                t=last.saturating_sub(turn);
                let score=if battle_won {1.} else {0.8*d*d+0.15*d*(1.-(-(t as f32)/4.).exp())};
                let part=[0.,0.1,0.3,0.5,1.][stage as usize]*score;
                components[stage as usize]+=part;reward+=part;
                if battle_won {boss_pass.push(stage);}
            }
            fights.push(json!([high_act,tier,stage,enc,entry_hp,o.run.hp,used,fight_steps,battle_won,d,t]));
        }
        high_act=high_act.max(o.run.act);
'''+s[b:]
    edit('if practice && battle_won{break "BattleVictory".into();}','if job.mode=="root" && ended {break if battle_won {"BattleVictory"}else{"Death"}.into();}')
    edit('"floor":high_floor','"fights":fights,"skips":skips,"skip_resources":skip_resources,"components":components,"rest":rest_picks,"floor":high_floor')
    (lib/'bin/fw5.rs').write_text(s,encoding='utf8')
if __name__=='__main__': prepare()
