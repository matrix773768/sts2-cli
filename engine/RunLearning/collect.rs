use super::*;
use rand::{rngs::StdRng, Rng, SeedableRng};
use spire_engine::environment::Outcome;
use std::io::{BufWriter, Write};

#[path = "preview.rs"]
mod preview;
use spire_engine::entity_input::View;
use sts2_core::run_manager::RunAction::{self,*};
fn gold(v:View)->Option<usize>{v.run.rewards.iter().find(|r|r.1.strip_prefix("Gold/").and_then(|x|x.parse::<i32>().ok()).is_some_and(|n|n>0)).map(|r|r.0)}
fn blood(v:View,a:RunAction)->bool{
 let (kinds,slots)=v.combat.map_or((&v.run.potions,&v.run.potion_slots),|b|(&b.potions,&b.potion_slots));
 let slot=match a {DrinkPotion{potion_slot,..}|UsePotionOutOfCombat{potion_slot}=>potion_slot,_=>return false};
 slots.iter().position(|s|*s as usize==slot).is_some_and(|i|kinds[i]=="BloodPotion")
}
fn hp(v:View)->i32 {v.combat.map_or(v.run.hp,|b|b.hp)}
fn maxhp(v:View)->i32 {v.combat.map_or(v.run.max_hp,|b|b.max_hp)}
fn belt(v:View)->usize {v.combat.map_or(v.run.potions.len(),|b|b.potions.len())}
fn correct(v:View,a:RunAction)->Option<RunAction>{
 let idx=gold(v)?;
 if v.run.relics.iter().any(|(r,_)|matches!(r.as_str(),"Ectoplasm"|"DragonFruit"|"BowlerHat")){return None;}
 if a==(SkipReward{idx}) || (a==ProceedRewards && v.run.rewards.len()==1) {Some(TakeReward{idx})} else {None}
}


fn vector<T>(buf: &mut Vec<u8>, v: &[T], mut encode: impl FnMut(&mut Vec<u8>, &T)) {
    buf.extend_from_slice(&(v.len() as u32).to_le_bytes());
    for x in v {
        encode(buf, x)
    }
}
fn write_frame(
    buf: &mut Vec<u8>,
    p: &Packed,
    g: &Graph,
    idx: usize,
    lp: f32,
    value: f32,
    reward: f32,
    combat: bool,
) {
    buf.extend_from_slice(&(idx as u32).to_le_bytes());
    for x in [lp, value, reward] {
        buf.extend_from_slice(&x.to_le_bytes())
    }
    buf.push(u8::from(combat));
    macro_rules! column {
        ($v:expr) => {
            vector(buf, $v, |b, x| b.extend_from_slice(&x.to_le_bytes()))
        };
    }
    macro_rules! matrix {
        ($v:expr) => {
            vector(buf, $v, |b, row| {
                for x in row {
                    b.extend_from_slice(&x.to_le_bytes())
                }
            })
        };
    }
    column!(&p.ids);
    column!(&p.weights);
    column!(&p.ends);
    column!(&p.groups);
    column!(&p.static_rows);
    matrix!(&p.links);
    column!(&p.focus);
    matrix!(&p.actions);
    column!(&g.kinds);
    matrix!(&g.send);
    matrix!(&g.recv);
}
pub fn run(a: &Assets, f: &Features, r: &Rules, net: &Policy, work: &Path, jobs: &Value) {
    let mut report = vec![];
    let mut file = BufWriter::new(fs::File::create(work.join("rollout.bin")).unwrap());
    for job in jobs.as_array().unwrap() {
        let seed = job["seed"].as_u64().unwrap() as u32;
        let train = job["sample"] == true;
        let mut rng = StdRng::seed_from_u64(job["rng"].as_u64().unwrap());
        let mut d = Driver::new(seed);
        let mut frame = d.observe();
        let task = job["task"].as_str().unwrap_or("A");
        let practice = task == "C";
        let mut tape = vec![];
        let mut acts = vec![];
        let harvest = job["record_roots"] == true;
        assert!(!harvest || (train && task == "A" && job.get("prefix").is_none()));
        let mut entries = vec![];
        let replay_clock = std::time::Instant::now();
        if let Some(prefix) = job["prefix"].as_array() {
            for physical in prefix {
                let native = physical.as_u64().unwrap() as usize;
                let local = (0..frame.view().menu.len())
                    .find(|&i| frame.native_index(i) == Some(native)).expect("prefix binding");
                frame = d.step(&frame, local).expect("natural prefix replay");
            }
            assert_eq!(frame.view().run.floor as i64, job["floor"].as_i64().unwrap());
            assert_eq!(frame.view().run.act as u64, job["act"].as_u64().unwrap());
            assert_eq!(d.environment().encounter().map(|x| x.0), job["enc"].as_str());
            assert!(frame.view().combat.is_some() && d.environment().outcome().is_none());
            if job["audit_root"] == true || job["measure_prefix"] == true {
                let (_, room, boss) = d.environment().encounter().expect("natural encounter");
                assert_eq!(Some(room), job["room"].as_str());
                assert_eq!(Some(boss as u64), job["boss"].as_u64());
            }
        }
        if job["hidden_test"]==true {
            let base=d.environment().clone();
            let mut original=None;
            for (order,rng) in [(false,false),(true,false),(false,true)]{
                let mut env=base.clone();
                if order||rng {spire_engine::rep3_witness::hidden(&mut env,order,rng);}
                let mut driver=Driver::from_environment(env);
                let frame=driver.observe();
                let v=frame.view();
                let mut enc=Encoder::default();
                let s=enc.encode(v,a);
                let mut p=prepare(s,a,f);
                preview::add(&mut p,v);
                let g=net.graph(s,&p,r);
                let pred=net.1.borrow_mut().run_phase(&p,&g,false,1.,true);
                let output=(p,pred.logits,pred.values,pred.prob,pred.aux);
                if let Some(reference)=&original{assert!(reference==&output);}else{original=Some(output);}
            }
            report.push(json!({"task":task,"seed":seed,"rng":job["rng"],"hidden_test":true}));
            continue;
        }
        let replay_us = replay_clock.elapsed().as_micros() as u64;
        if job["audit_root"] == true {
            assert!(practice && !train && job["prefix"].is_array());
            report.push(json!({"seed":seed,"rng":job["rng"],"task":task,"replay_us":replay_us}));
            continue;
        }
        assert!(!practice || job["prefix"].is_array());
        let mut enc = Encoder::default();
        let mut high = frame.view().run.floor;
        let mut steps = 0;
        let mut data = vec![];
        let (mut previous, mut stage) = (None, 0u8);
        let mut bosses = vec![];
        let mut passed = vec![];
        let mut facts=vec![];
        let start_hp=hp(frame.view());
        let start_max=maxhp(frame.view()).max(1);
        let mut pruned=0; let mut coverage=[0usize;11]; let mut candidates=0; let mut preview_ns=0u64; let mut menus=vec![];
        let mut reward_sum = 0.;
        let mut fingerprint = 0u64;
        let status = loop {
            if let Some(end) = d.environment().outcome() {
                break format!("{end:?}");
            }
            if d.navigation_loop() {
                break "PolicyNavigationLoop".into();
            }
            if steps >= 2500 {
                break "Truncated".into();
            }
            let v = frame.view();
            let combat = v.combat.is_some();
            let encounter=if combat {d.environment().encounter()}else{None};
            let fight=if combat {Some((v.run.floor,encounter))}else{None};
            if combat && previous!=fight {
                let (id, room, b) = d
                    .environment()
                    .encounter()
                    .unwrap_or(("unknown", "Special", 0));
                if harvest && (v.run.act >= 2 || room == "Elite" || b > 0) {
                    entries.push(json!({"pos":tape.len(),"floor":v.run.floor,"act":v.run.act,
                        "enc":id,"room":room,"boss":b}));
                }

                stage = b;

                if b > 0 {
                    bosses.push(b)
                }
            }
            let s = enc.encode(v, a);
            let mut filtered;
            let s=if job["prune"]==true {
                filtered=s.clone();
                filtered.actions.retain(|a| {
                    let action=v.menu[a.native_menu_index as usize];
                    if correct(v,action).is_some_and(|other|v.menu.contains(&other)){return false}
                    if hp(v)!=maxhp(v){return true}
                    if let RestOption{idx}=action {
                        if v.run.rest_options.len()==2 && v.run.rest_options.get(idx).is_some_and(|s|s=="Rest") &&
                        v.run.rest_options.iter().any(|s|s=="Smith { enabled: true }") &&
                        !v.run.relics.iter().any(|(s,_)|matches!(s.as_str(),"StoneHumidifier"|"DreamCatcher"|"TinyMailbox")){return false}
                    }
                    !v.combat.is_some_and(|b|blood(v,action) && b.powers.is_empty() && belt(v)<v.run.belt_capacity as usize &&
                        !b.relics.iter().any(|(s,_)|matches!(s.as_str(),"ReptileTrinket"|"BeltBuckle")) &&
                        s.actions.iter().any(|candidate|{let a=v.menu[candidate.native_menu_index as usize];!blood(v,a)&&!matches!(a,DiscardPotion{..})}))
                });
                pruned+=s.actions.len()-filtered.actions.len();
                &filtered
            }else{s};
            let mut p = prepare(s,a,f);
            let clock=std::time::Instant::now();
            let hits=preview::add(&mut p,v);
            preview_ns+=clock.elapsed().as_nanos() as u64;
            for i in 0..11 {coverage[i]+=hits[i];}
            candidates+=p.actions.len();
            if p.actions.is_empty() {
                break "EmptyMenu".into();
            }
            let g = net.graph(s, &p, r);
            let temp=job["temperature"].as_f64().unwrap_or(1.) as f32;
            let pred=net.1.borrow_mut().run_phase(&p,&g,!combat,temp,job["audit_menu"]==true);
            if job["audit_menu"]==true {menus.push(json!([pred.logits,pred.prob,pred.values,p.actions,pred.aux]));}
            if train && job["eval"]!=true {
                let left=v.combat.map_or(0.,|b|{
                    let (h,m)=b.enemies.iter().filter(|e|e.hp>0).fold((0,0),|(h,m),e|(h+e.hp,m+e.max_hp));
                    h as f32/m.max(1) as f32
                });
                facts.push(json!([v.run.floor,stage,!v.offers.map_moves.is_empty(),hp(v),maxhp(v),left]));
            }
            let best = (0..pred.logits.len())
                .reduce(|i, j| {
                    if pred.logits[j] > pred.logits[i] {
                        j
                    } else {
                        i
                    }
                })
                .unwrap();
            let idx = if train {
                let mut u = rng.gen::<f32>();
                pred.prob
                    .iter()
                    .position(|&w| {
                        u -= w;
                        u < 0.
                    })
                    .unwrap_or(best)
            } else {
                best
            };
            let native=p.actions[idx][2] as usize;
            let local=native-usize::from(v.masked.is_some_and(|m|m<native));
            assert_eq!(frame.native_index(local),Some(native));
            assert_eq!(p.actions[idx][2], native as i32);
            if job.get("task").is_some() {
                acts.push(v.run.act);
                if task == "A" { tape.push(native); }
            }
            let next = match d.step(&frame, local) {
                Ok(x) => x,
                Err(e) => break format!("{e:?}"),
            };
            if job["audit_menu"]==true {
                let start=p.ends[p.groups.len()+idx-1] as usize;
                let end=p.ends[p.groups.len()+idx] as usize;
                let after=next.view();
                for j in start..end {
                    let token=p.ids[j];
                    let expected=((p.weights[j]-1.)*16.).round() as i32;
                    let actual=match (token,v.menu[native],v.combat,after.combat) {
                        (13997,PlayCard{..},Some(b),Some(c))=>Some(c.block-b.block),
                        (13999,PlayCard{target:Some(t),..},Some(b),Some(c)) if b.enemies.len()==c.enemies.len() &&
                            b.enemies[t as usize].kind==c.enemies[t as usize].kind=>Some(b.enemies[t as usize].hp-c.enemies[t as usize].hp.max(0)),
                        (14001,UsePotionOutOfCombat{..},None,None)=>Some(hp(after)-hp(v)),
                        (14005,PlayCard{..},Some(_),Some(c))=>Some(c.energy),
                        _=>None
                    };
                    if let Some(realized)=actual {assert_eq!(expected,realized,"public preview {token} seed {seed} step {steps}");}
                }
            }
            fingerprint = fingerprint.rotate_left(7) ^ native as u64;
            steps += 1;
            previous=fight;
            let v = next.view();
            let advanced=(v.run.floor-high).max(0);
            high=high.max(v.run.floor);
            let death=matches!(d.environment().outcome(),Some(Outcome::Death));
            let victory=matches!(d.environment().outcome(),Some(Outcome::Victory));
            let next_fight=if v.combat.is_some(){Some((v.run.floor,d.environment().encounter()))}else{None};
            let ended=combat && (next_fight!=fight || death || victory);
            let won_stage=if ended && !death {stage}else{0};
            if won_stage>0 {passed.push(won_stage);}
            let fight_end=practice && ended;
            let fight_won=fight_end && !death;
            let mut reward=0.02*advanced as f32+[0.,0.5,0.5,1.5,0.][won_stage as usize]+if victory{4.}else{0.};
            if practice {
                reward=if !fight_end {0.} else {
                    let final_hp=if fight_won{hp(v)}else{0};
                    let (remain,total,_)=if stage>0 && death {d.environment().boss_progress(encounter.unwrap().0)}else{(0,0,0)};
                    let progress=if total>0 {(1.-remain as f32/total as f32).clamp(0.,1.)}else{0.};
                    (if fight_won {1.} else {-1.})+(final_hp-start_hp) as f32/start_max as f32+
                    if stage==0 {0.}else if fight_won {0.5}else{0.5*progress}
                };
            }
            reward_sum += reward;
            if train && job["eval"]!=true {
                write_frame(
                    &mut data,
                    &p,
                    &g,
                    idx,
                    pred.prob[idx].ln(),
                    pred.values[usize::from(practice)],
                    reward,
                    combat,
                )
            }
            frame = next;
            if fight_end { break if fight_won { "BattleVictory" } else { "Death" }.into(); }
        };
        assert!(
            !matches!(status.as_str(), "EmptyMenu" | "Illegal" | "EnginePanic"),
            "collector {seed}: {status}"
        );
        let valid = status == "Death" || status == "Victory" || (practice && status == "BattleVictory");
        if valid && train {
            file.write_all(&data).unwrap()
        }
        let mut row = json!({"seed":seed,"steps":steps,"valid":valid,"status":status,"floor":high,"act":frame.view().run.act,"reward":reward_sum,"boss":bosses,"pass":passed,"actions_hash":format!("{fingerprint:016x}")});
        if job.get("task").is_some() {
            row["task"] = json!(task);
            row["rng"] = job["rng"].clone();
            row["acts"] = json!(acts); row["facts"]=json!(facts); row["coverage"]=json!(coverage); row["candidates"]=json!(candidates);row["preview_ns"]=json!(preview_ns); if !menus.is_empty(){row["menus"]=json!(menus);} row["final_hp"]=json!(hp(frame.view())); row["pruned"]=json!(pruned);
            if job["measure_prefix"] == true { row["replay_us"] = json!(replay_us); }
            if harvest && valid && !entries.is_empty() {
                row["entries"] = json!(entries);
                row["tape"] = json!(tape);
            }
            if task == "A" && status == "Victory" { row["tape"] = json!(tape); }
        }
        report.push(row);
    }
    file.flush().unwrap();
    save(&work.join("episodes.json"), &json!(report))
}


