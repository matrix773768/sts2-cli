"""Patch just the pinned offline copy. Fail if any anchor is ambiguous."""
from pobase import *
def splice(t,s,r):
 assert t.count(s)==1,(s[:100],t.count(s))
 return t.replace(s,r)
def overlay(src):
 files={}
 k='src/capacity/model.rs';t=(src/k).read_text('utf8')
 anchor='scratch: &mut Messages, outside:bool, temp:f32, audit:bool, ranks_only:bool,'
 part=t.index(anchor);pos=t.index('let mut ns = [0; 6];',part)
 t=t[:pos]+'''POR_COUNT.with(|c| {let mut v=c.get(); v[usize::from(outside)]+=1;
            assert!(outside || !POR_GUARD.with(|g|g.get()),"unexpected combat evaluation");c.set(v);});
        '''+t[pos:]+'''
thread_local!{
 static POR_COUNT:std::cell::Cell<[u64;2]>=const{std::cell::Cell::new([0;2])};
 static POR_GUARD:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};
}
pub fn por_gate(no_combat:bool)->[u64;2] {
    POR_GUARD.with(|g|g.set(no_combat)); POR_COUNT.with(|c|c.replace([0;2]))
}
'''
 files[k]=t.encode()
 k='src/bin/collect.rs';t=(src/k).read_text('utf8')
 t='#[path="por.rs"] mod por;\n'+t
 # One episode owns its meter, recursive conditional samples only accumulate.
 t=splice(t,'let sampled = job["paired_sample"].as_u64();','''let sampled = job["paired_sample"].as_u64();
        if live.is_none() {por::begin(&job["por"]);}
        let pc=por::cfg();''')
 t=splice(t,'let episode=report.last_mut().unwrap();','''let episode=report.last_mut().unwrap();
        if live.is_none() && pc.on {episode["por"]=por::finish();}''')
 a=t.index('            let encode_timer=Instant::now();')
 b=t.index('            let co_target=',a)
 c=t.index('            let actor_timer=',b)
 d=t.index('            if job["audit_menu"]==true',c)
 old=t[a:b].replace('profile.actor_encoding_ns+=encode_timer.elapsed().as_nanos() as u64;', 'let enc_ns=por::ns(encode_timer);profile.actor_encoding_ns+=enc_ns;')
 co=t[b:c].replace('co_net::co_begin(co_target,&job["co_head"]);','if co_target&&!pc.skip(1){co_net::co_begin(true,&job["co_head"]);}else{co_net::co_stop();}')
 pred=t[c:d].replace('profile.actor_forward_ns+=actor_timer.elapsed().as_nanos() as u64;', 'let fwd_ns=por::ns(actor_timer);profile.actor_forward_ns+=fwd_ns;')
 t=t[:a]+co+'''            let kind=if !combat {0}else if sampled.is_some(){if steps<force_len{5}else{6}}
                else if !queued.is_empty(){2}else if job["search"]==true&&steps>=force_len{1}else{7};
            let no_net=combat && pc.skip(kind);
            let (p,g,pred,root_order)=if no_net {
                assert!(!train && job["eval"]==true && job["open"]==true && job["audit_menu"]!=true);
                let timer=Instant::now();
                let order=if kind==1 || kind==6 || kind==7 {por::rank(v,kind,&[])}
                   else {all_ranked(v,&[])};
                if order.is_empty(){break "EmptyMenu".into();}
                let mut p=Packed::default();
                p.actions=order.iter().map(|&x|[0,0,x as i32]).collect();
                candidates+=p.actions.len();
                let pred=Prediction{logits:Vec::new(),prob:Vec::new(),values:[0.;2],aux:Vec::new()};
                por::paid(kind,false,0,0,por::ns(timer));
                (p,Graph::default(),pred,order)
            } else {
'''+old+pred+'''            por::paid(kind,true,enc_ns,fwd_ns,0);
            (p,g,pred,Vec::new())
            };
'''+t[d:]
 t=splice(t,'let best = (0..pred.logits.len())','let best = if no_net{0}else{(0..pred.logits.len())')
 t=splice(t,'.unwrap();\n            let idx = if train {','.unwrap()};\n            let idx = if train {')
 t=splice(t,'let ranked=co_rank(v,&p,&pred.logits,&[],!co_greedy);','''let ranked=if no_net{root_order}else{co_rank(v,&p,&pred.logits,&[],!co_greedy)};
            por::start(steps as u64,entry_step as u64,v);''')
 t=splice(t,'let out=open_plan(&d,a,f,r,net,&ranked,salt,cap as usize);','''let size=pc.amount(v,cap as usize);if pc.tier>0{log["por_limit"]=json!(size);}
                let out=open_plan(&d,a,f,r,net,&ranked,salt,size.0);''')
 t=splice(t,'if choices.len()<2 {ending_refusals=0;}','''if choices.len()<2 {ending_refusals=0;}
            por::end(&log,!queued.is_empty(),native,baseline);''')
 t=splice(t,'let samples=cache_samples(a,f,r,net,job,&d,v,baseline,&keys);','''por::chance(0);let samples=cache_samples(a,f,r,net,job,&d,v,baseline,&keys);''')
 t=splice(t,'let samples: Vec<_> = actions.iter().map(|&first| {','por::chance(1);let samples: Vec<_> = actions.iter().map(|&first| {')
 t=splice(t,'let mut shell=Driver::from_environment(root.environment().search_copy(salt));','''let init_clock=Instant::now();let mut shell=Driver::from_environment(root.environment().search_copy(salt));''')
 t=splice(t,'let mut exact:Vec<Option<sts2_core::CombatState>>=vec![];', '''let mut exact:Vec<Option<sts2_core::CombatState>>=vec![];por::cost(0,init_clock);''')
 t=splice(t,'let node=queue.pop_front().unwrap();','let clone_clock=Instant::now();let node=queue.pop_front().unwrap();')
 t=splice(t,'if node.path.is_empty(){out.root_tried+=1;}','por::cost(1,clone_clock);if node.path.is_empty(){out.root_tried+=1;}')
 t=splice(t,'let mut state=None;let mut end=None;let stop;', 'let mut state=None;let mut end=None;let stop;por::pin(frame.frame().view(),next,reference);')
 t=splice(t,'*out.stops.entry(stop).or_insert(0)+=1;', 'por::forget();*out.stops.entry(stop).or_insert(0)+=1;')
 t=splice(t,'actions.push(next);out.transitions+=1;', 'actions.push(next);out.transitions+=1; let step_clock=Instant::now();')
 t=splice(t,'out.known_draws+=','por::cost(2,step_clock);out.known_draws+=')
 t=splice(t,"out.known_draws+=sts2_core::REP12_KNOWN.with(|v|v.replace(0));",'''let drawn=sts2_core::REP12_KNOWN.with(|v|v.replace(0));
            out.known_draws+=drawn;
            if por::cfg().guard && drawn>0 && matches!(&moved,Ok(Ok(_))) &&
                before.view().combat.is_some_and(|b|b.enemies.iter().any(|e|e.powers.iter().any(|(s,n)|s=="PersonalHive"&&*n>0))) {
                stop="public_reobserve";break;
            }''')
 t=splice(t,"let mut expected=Value::Null;let mut tape","let mut snapshots=Vec::new();let mut expected=Value::Null;let mut tape")
 t=splice(t,"let local=native-usize::from(v.masked.is_some_and(|m|m<native));",'''if pc.watch && sampled.is_none() && combat {
                if steps==entry_step{snapshots.clear();}
                snapshots.push(json!([steps,v.combat,native,audit_binding(v,native),&queued,&expected]));
            }
            let local=native-usize::from(v.masked.is_some_and(|m|m<native));''')
 t=splice(t,'out.known_draws+=drawn;', '''out.known_draws+=drawn;
            // v0.113 transfers a whole filtered draw subsequence into exhaust in its
            // hidden order. Never accept a deterministic endpoint using that order.
            if por::cfg().guard && binding["card"]=="Florescence" && matches!(&moved,Ok(Ok(_))) {
                stop="ordered_zone";break;
            }''')
 t=splice(t,'let order=open_scores(after.view(),a,f,r,net,&actions,reference);','''let order=if por::cfg().mode>0 && !(reference && matches!(por::cfg().mode,4|7)) {
                        let t=Instant::now();let order=por::rank(after.view(),3,&actions);
                        por::paid(if reference{3}else{4},false,0,0,por::ns(t));order
                    }else{open_scores(after.view(),a,f,r,net,&actions,reference)};''')
 t=splice(t,'let parent=Rc::new((branch.clone(),after));','let t=Instant::now();let parent=Rc::new((branch.clone(),after));por::cost(1,t);')
 t=splice(t,'let mut encoder=Encoder::default();\n    let mut filtered=battle_local::local','let enc_clock=Instant::now();let mut encoder=Encoder::default();\n    let mut filtered=battle_local::local')
 t=splice(t,'let g=net.graph(&local,&p,r);let logits=net.1.borrow_mut().open_logits(&p,&g);','''let g=net.graph(&local,&p,r);let enc_ns=por::ns(enc_clock);let t=Instant::now();
    let logits=net.1.borrow_mut().open_logits(&p,&g);
    por::paid(if reference{3}else{4},true,enc_ns,por::ns(t),0);''')
 # Restore actual ancestor before a single encounter, keep full natural B/C dispatch.
 t=splice(t,'let fight_end=(practice || outer_battle) && ended;', 'let fight_end=(practice || outer_battle || job["por_entry"]==true) && ended;')
 t=splice(t,'if steps >= 2500 {','if steps + (if job["por_entry"]==true{job["prefix"].as_array().unwrap().len()}else{0}) >= 2500 {')
 t=splice(t,'if choices.is_empty() && (practice || route_first)', 'let mut priced_first=false; if choices.is_empty() && (practice || route_first)')
 t=splice(t,'let choice=first_action_request(', 'priced_first=true;let choice=first_action_request(')
 t=splice(t,'por::end(&log,!queued.is_empty(),native,baseline);','''if pc.dose>0 && !priced_first && queued.is_empty() && legal>1 && sampled.is_none() {
                assert_eq!(native,baseline);
                let t=Instant::now();
                native=por::compare(a,f,r,net,job,&d,v,baseline,&ranked,steps,entry_step,encounter.map_or("Unknown",|e|e.1),&log);
                log["por_decision"]=json!(native);por::cost(3,t);
            }
            por::end(&log,!queued.is_empty(),native,baseline);''')
 # Appended counterfactuals for instrumentation only, prior episode untouched.
 t=splice(t,'if live.is_none() {por::begin(&job["por"]);}', 'if live.is_none() {por::begin(&job["por"]);por::observation::begin(job["por"]["observe"]==true);}')
 t=splice(t,'let binding=audit_binding(before.view(),next);','''let uid=por::observation::visit(branch.environment(),before.view(),next,limit-out.transitions);
            let binding=audit_binding(before.view(),next);''')
 t=splice(t,'let order=if por::cfg().mode>0','''por::observation::after(branch.environment(),&actions,uid);
                    let order=if por::cfg().mode>0''')
 t=splice(t,'let logits=net.1.borrow_mut().open_logits(&p,&g);','let logits=por::observation::logits(&p,&g,||net.1.borrow_mut().open_logits(&p,&g));')
 t=splice(t,'let ranked=if no_net{root_order}', '''if pc.twin {por::shadow(&d,v,a,f,r,net,job["salt"].as_u64().unwrap_or(129));}
            if pc.observe{por::observation::start(settled.len(),b.round as u32,steps);}
            let ranked=if no_net{root_order}''')
 t=splice(t,'por::end(&log,!queued.is_empty(),native,baseline);','por::end(&log,!queued.is_empty(),native,baseline); if pc.observe{por::observation::record();}')
 t=splice(t,'while out.transitions<limit && !queue.is_empty(){','''let mut redirected=false;
    while out.transitions<limit && !queue.is_empty(){
        if !redirected && por::cfg().anchor!=0{redirected=por::anchor::redirect(root,parent.1.view(),&out,&mut queue,limit);}''')
 t=splice(t,'assert_eq!(&expected,reached.expect("planned C missing"));','''if reached!=Some(&expected) && pc.on {
                        if let Some(sink)=std::env::var_os("POR_FAULTS"){
                           let id=format!("c-{}-{}-{}.json",std::process::id(),seed,std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos());
                           let dump=json!({"seed":seed,"step":steps,"entry":entry_step,"snapshots":snapshots,"before":frame.view().combat,"actual":v.combat,
                            "wanted":expected,"reached":reached,"ended":ended,"death":death,"tape":tape,"decision":decisions,
                            "last":menu_log.last(),"room":encounter.map(|x|x.0),"bindings":frame.view().menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>()});
                           let mut file=std::fs::OpenOptions::new().write(true).create_new(true).open(std::path::PathBuf::from(sink).join(id)).unwrap();
                           file.write_all(&serde_json::to_vec(&dump).unwrap()).unwrap();file.sync_all().unwrap();
                        }
                    }
                    assert_eq!(&expected,reached.expect("planned C missing"));''')
 t=splice(t,'por::end(&log,!queued.is_empty(),native,baseline);','''if pc.challenge>0 && reference && choices.len()>=2 && !queued.is_empty() && sampled.is_none() &&
                   !choices.iter().any(|q|q["end"]["terminal"]==true && q["end"]["hp"].as_i64().unwrap_or(0)>0) {
                let t=Instant::now();let lead=*queued.front().unwrap();
                let alternative=por::challenge::contest(a,f,r,net,job,&d,v,lead,&ranked,steps,entry_step,encounter.map_or("Unknown",|e|e.1),&log);
                por::cost(6,t);
                if alternative!=lead{
                    let id=log.as_object_mut().unwrap().remove("chosen").unwrap();
                    log["score_only"]=id.clone();
                    log["por_replaced"]=id;
                    log["por_decision"]=json!(alternative);
                    queued.clear();expected=Value::Null;native=alternative;
                }
            }
            por::end(&log,!queued.is_empty(),native,baseline);''')
 files[k]=t.encode()
 files['src/environment.rs']=(src/'src/environment.rs').read_bytes()+bytes([10])+(HERE/'observed_env.rs').read_bytes()
 for p in HERE.glob('*.rs'):files['src/bin/'+p.name]=p.read_bytes()
 return files
