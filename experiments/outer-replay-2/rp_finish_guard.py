"""SF8 is an opt-in arbitration after ordinary deterministic menu scoring."""
from rl_backend import once

STATE=r"""
        // Best public progress since combat start. Turn, draw order, block and cycling
        // relic counters do not by themselves constitute progress toward settlement.
        let mut rp2_progress=(i64::MAX,i32::MIN,i32::MIN,0u32,0usize,0u32);
        let rp2_enabled=job["rp2_guard"]==true;
"""
TRACK=r"""
            if rp2_enabled && steps>=force_len {
                let burden=b.enemies.iter().map(|e|i64::from(e.hp.max(0))).sum::<i64>();
                let m=&mut rp2_progress;
                if burden<m.0 || b.max_hp>m.1 || b.gold>m.2 || v.run.deck.len()>m.4 {
                    m.3=b.round;
                    m.5=0;
                }
                m.0=m.0.min(burden);
                m.1=m.1.max(b.max_hp);
                m.2=m.2.max(b.gold);
                m.4=m.4.max(v.run.deck.len());
            }
"""
RECOVER=r"""
                if rp2_enabled && reference && !forced && steps>=force_len {
                    let m=&mut rp2_progress;
                    let quiet=b.round.saturating_sub(m.3);
                    let mut admissible=None;
                    for (i,opt) in choices.iter().enumerate() {
                        let end=&opt["end"];
                        let path=opt["actions"].as_array().unwrap();
                        if end["terminal"]!=true || path.len()!=1 ||
                            end["hp"].as_i64().unwrap_or(0)<i64::from(b.max_hp) {continue;}
                        let x=path[0].as_u64().unwrap() as usize;
                        if let PlayCard{hand_idx,..}=v.menu[x] {
                            let c=b.hand[hand_idx].kind.as_str();
                            let grows=matches!(c,"Feed"|"HandOfGreed"|"TheScythe"|"GeneticAlgorithm"|"RitualDagger"|"LessonLearned");
                            if admissible.is_none() || grows {admissible=Some((i,x,grows));}
                            if grows {break;}
                        }
                    }
                    if let Some((idx,action,grows))=admissible {
                        if choices[chosen]["end"]["terminal"]!=true {
                            m.5+=1;
                            let reserve=v.run.deck.iter().any(|c|matches!(c.kind.as_str(),
                               "Feed"|"HandOfGreed"|"TheScythe"|"GeneticAlgorithm"|"RitualDagger"|"LessonLearned"|"TheHunt"));
                            let limit=if reserve && !grows {24} else {8};
                            if quiet>=limit && m.5>=4 {
                                execution=idx;
                                log["ending_recovery"]=json!({"policy":"SF8","planned":chosen,"executed":idx,
                                    "action":action,"refusals":m.5,"quiet":quiet,"threshold":limit,
                                    "reserve":reserve,"growth_finish":grows,"win_hp":choices[idx]["end"]["hp"],
                                    "current_hp":b.hp,"cap":b.max_hp,"burden":m.0,"gold":b.gold,
                                    "potions":b.potions,"relics":b.relics});
                            }
                        }
                    }
                }
"""
# Opportunity diagnostics are opt-in and apply to deterministic first-encounter
# proposals only. Per-option auxiliary data is from the public menu/boards.
CONTEXT=r"""let rp2_info=if job["rp2_resource"]==true && reference &&
                    encounter.is_some_and(|e|e.2==3) {
                    let direct=choices.iter().map(|o|{
                        let a=o["actions"][0].as_u64().unwrap() as usize;
                        matches!(v.menu[a],DrinkPotion{..}|DiscardPotion{..})
                    }).collect::<Vec<_>>();
                    Some(json!({"potion":direct,"stock":b.potions.len(),"hp":b.hp,"cap":b.max_hp,
                        "step":steps,"round":b.round,"tail":b.relics.iter().any(|x|x.0=="LizardTail")}))
                } else {None};
                """


def live(code):
    code=once(code,'let mut rr_units=vec![];',STATE+'let mut rr_units=vec![];')
    code=once(code,'ending_refusals=0;if b>=3','rp2_progress=(i64::MAX,i32::MIN,i32::MIN,0,0,0);ending_refusals=0;if b>=3')
    anchor='let b=v.combat.unwrap();let open=job["open"]==true;'
    code=once(code,anchor,anchor+TRACK)
    code=once(code,'let mut execution=chosen;','let mut execution=chosen;'+RECOVER)
    code=once(code,'chance_root:Option<Value>,','rp2_info:Option<Value>,\n                    #[serde(skip_serializing_if="Option::is_none")]\n                    chance_root:Option<Value>,')
    code=once(code,'let query=Query{c_menu:&choices,',CONTEXT+'let query=Query{rp2_info,c_menu:&choices,')
    return code
