"""Overlay only on the pinned POR-2 l2 build. No new simulator rule or model."""
from pobase import *
def sub(code,a,b):
 assert code.count(a)==1,(code.count(a),a[:100]);return code.replace(a,b)
def overlay(parent):
 c='src/bin/collect.rs';p='src/bin/por.rs'
 s=(parent/c).read_text('utf8');u=(parent/p).read_text('utf8')
 # Width only. Default 192 even on conditioned rollouts.
 u=sub(u,'c.cap<=384','c.cap<=3072')
 m='let start_max=maxhp(frame.view()).max(1);'
 s=sub(s,m,m+"""
        let top=live.is_none() && sampled.is_none() && pc.zero();
        let online=top && job["deep_live"]==true;
        let cut=if top {job["resalt_at"].as_u64().map(|j|j as usize)}else{None};
        let horizon=if top {job["deep_rounds"].as_u64().unwrap_or(0)as usize}else{0};
        let tracking=online || horizon>0 || (top && job["deep_inspect"]==true);
        let mut deep_cs:Vec<Value>=vec![];let mut obs:Vec<Value>=vec![];
        let mut paid=0usize;let mut marks:Vec<Value>=vec![];
        let mut root_seen=Value::Null;
        if horizon>0 {assert!(cut.is_some() && !online && pc.cap==192);}
 """)
 m='            let v = frame.view();'
 s=sub(s,m,'''
            if cut==Some(steps) {
              assert!(job["por_entry"]==true && queued.is_empty() && steps<=force_len);
              let mut alt=Driver::from_environment(d.environment().paired_world(job["resalt_key"].as_u64().unwrap()));
              let y=alt.observe();
              if frame.view().combat!=y.view().combat || frame.view().menu!=y.view().menu ||
                 frame.view().masked!=y.view().masked || frame.view().run.deck!=y.view().run.deck {
                break "ConditionalPublicMismatch".into();
              }
              d=alt;frame=y;
            }
'''+m+'''
            if cut==Some(steps) || (tracking && v.combat.is_some() && steps>=cut.unwrap_or(0)){
                let state=json!([v.combat,v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),v.masked,
                    v.run.deck,v.run.relics,v.run.potions,v.run.gold,v.run.floor,v.run.act]);
                if cut==Some(steps){root_seen=state.clone();}
                if tracking{obs.push(state);}
            }
''')
 m='entry_hp=hp(v);'
 s=sub(s,m,m+'paid=0;if online{let first=obs.pop().unwrap();obs.clear();obs.push(first);}')
 m='por::end(&log,!queued.is_empty(),native,baseline);'
 s=sub(s,m,m+'''
            if online && paid<job["deep_budget"].as_u64().unwrap()as usize
                && reference && choices.len()>=2 && b.choice.is_none() && log["chosen"].is_u64() {
                let parent=log["chosen"].as_u64().unwrap()as usize;
                assert!(!queued.is_empty() && expected!=Value::Null);
                let (enc,room,boss)=encounter.unwrap();
                let ask=json!({"deep_open":{"log":&log,"entry":entry_step,"enc":enc,"room":room,
                    "boss":boss,"floor":v.run.floor,"act":v.run.act,"obs":&obs,"tape":&tape}});
                println!("{}",ask);std::io::stdout().flush().unwrap();
                let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
                let response:Value=serde_json::from_str(line.trim()).expect("DEEP receipt");
                if let Some(i)=response.as_u64(){
                    let pick=i as usize;assert!(pick<choices.len());
                    paid+=1;
                    marks.push(json!([steps,parent,pick,paid]));
                    if pick!=parent{
                      queued=choices[pick]["actions"].as_array().unwrap().iter().map(|v|v.as_u64().unwrap()as usize).collect();
                      assert!(!queued.is_empty());
                      expected=choices[pick]["end"].clone();card_table.expand(&mut expected);
                      log["deep_pick"]=json!(pick);
                    }
                }else{assert!(response.is_null());}
            }
''')
 m='BOUNDARIES.with(|buf|for board in buf.borrow_mut().drain(..){c_rows.push(json!([steps,board]));});'
 s=sub(s,m,'''BOUNDARIES.with(|buf|for board in buf.borrow_mut().drain(..){
                if horizon>0 && steps>=cut.unwrap(){deep_cs.push(json!([steps,board]));}
                c_rows.push(json!([steps,board]));
            });''')
 m='frame = next; if measured'
 s=sub(s,m,'''frame = next;
            if horizon>0 && !ended {
                if deep_cs.len()>=horizon {
                   assert!(queued.is_empty() && expected.is_null() && steps>=force_len);
                   break "DeepLeaf".into();
                }
                if menu_log.len()>=job["deep_segments"].as_u64().unwrap()as usize && queued.is_empty(){
                   break "DeepLimit".into();
                }
            }
            if measured''')
 m='let episode=report.last_mut().unwrap();'
 s=sub(s,m,m+'''
        if tracking || cut.is_some(){episode["depth"]=json!({"obs":obs,"cs":deep_cs,"marks":marks,"root":root_seen});}
''')
 return {c:s.encode(),p:u.encode()}
