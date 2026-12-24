"""Bind a per-physical-segment constraint in one isolated derivative of W-safe."""
from pobase import *
from tgpatch import sub
def patch(s,edits):
 edits['src/bin/restrict.rs']=(HERE/'restrict.rs').read_bytes()
 s='#[path="restrict.rs"] mod focus;\n'+s
 p='src/bin/por.rs';u=(src/p).read_text('utf8')
 u=sub(u,'open_plan(d,a,f,r,net,&prior,salt,cap)','open_plan(d,a,f,r,net,&prior,salt,cap,&mut focus::Tree::default())')
 edits[p]=sub(u,'let menu=all_ranked(v,ranked);','let menu=ranked.to_vec();').encode()
 p='src/bin/challenge.rs'
 edits[p]=sub((src/p).read_text('utf8'),'let order=all_ranked(v,ranked);','let order=ranked.to_vec();').encode()
 s=sub(s,'let menu = all_ranked(public, ranked);','let menu = ranked.to_vec();')
 # Raw parent priors include all unmasked actions. Only explicit constraints remove bindings.
 s=sub(s,'let start_max=maxhp(frame.view()).max(1);','''
        let tx=live.is_none()&&job["por"]["target"]==true&&job["por_entry"]==true;
        let mut tgsteps=Vec::new();
        let mut memory=focus::State::default();
        let mut round0=None;
        let mut settings=focus::Rules::default();
        let start_max=maxhp(frame.view()).max(1);''')
 m='            let v = frame.view();'
 s=sub(s,m,'''            if tx && job["resalt_at"].as_u64()==Some(steps as u64) {
              assert!(queued.is_empty() && steps<=force_len);
              let mut alternate=Driver::from_environment(d.environment().paired_world(job["resalt_key"].as_u64().unwrap()));
              let check=alternate.observe();
              if frame.view().combat!=check.view().combat || frame.view().menu!=check.view().menu ||
               frame.view().masked!=check.view().masked || frame.view().run.deck!=check.view().run.deck {
                break "ConditionalPublicMismatch".into();
              }
              d=alternate;frame=check;
            }
'''+m+'''
            if tx && v.combat.is_some(){
              let round=v.combat.unwrap().round;
              if round0!=Some(round){memory=Default::default();round0=Some(round)}
              settings.limit=job["por"]["changes"].as_u64().map(|u|u as u16);
              settings.wide=job["por"]["wide"]==true;
              settings.split=job["por"]["split"]==true;
              settings.fixed=if steps==force_len{
               job["por"]["fixed"].as_u64().and_then(|i|d.environment().roster_identity().unwrap().get(i as usize).copied())
              }else{None};
            }
''')
 m='if order.is_empty(){break "EmptyMenu".into();}'
 s=sub(s,m,'''let mut order=order;
                if tx && kind==1{
                  let mem=if settings.wide{memory.w}else{memory.n};
                  mem.filter(v,&d,&mut order,settings,true);
                }
                '''+m)
 s=sub(s,'let legal=v.menu.len()-usize::from(v.masked.is_some());','let legal=ranked.len();')
 s=sub(s,'let out=open_plan(&d,a,f,r,net,&ranked,salt,size.0);','''
                let mut tree=focus::Tree::new(memory,settings,tx && job["por"]["detail_target"]==true);
                let out=open_plan(&d,a,f,r,net,&ranked,salt,size.0,&mut tree);
                if tx{log["target"]=tree.result();log["order"]=json!(ranked);}
''')
 s=sub(s,'salt:u64,limit:usize)->OpenMenu{','salt:u64,limit:usize,tree:&mut focus::Tree)->OpenMenu{')
 s=sub(s,'let frame=shell.observe();let ranked=all_ranked(frame.view(),prior);','''let frame=shell.observe();let mut ranked=all_ranked(frame.view(),prior);
    tree.decide(&shell,frame.view(),tree.root,&mut ranked,true);
    assert_eq!(prior,ranked.as_slice());''')
 s=sub(s,'let mut actions=node.path;let mut next=node.next;','let mut mem=tree.get(&node.path);let mut actions=node.path;let mut next=node.next;')
 m='routes.visit(before.view(),&branch,&actions,next);'
 s=sub(s,m,m+'tree.visit(&branch,before.view(),next,&mut mem,&actions);')
 m='por::cost(2,step_clock);'
 s=sub(s,m,m+'tree.landed(&actions);')
 m='if order.is_empty(){out.invalid+=1;stop="no_legal";break}'
 s=sub(s,m,'''let mut order=order;
                    tree.decide(&branch,after.view(),mem,&mut order,false);
                    '''+m)
 s=sub(s,'let parent=Rc::new((branch.clone(),after));','tree.cache.insert(actions.clone(),mem);let parent=Rc::new((branch.clone(),after));')
 s=sub(s,'routes.label(&actions,out.choices.len(),state.is_some());','tree.label(mem);routes.label(&actions,out.choices.len(),state.is_some());')
 m='            if chance_events && combat {'
 s=sub(s,m,'''            if tx && combat {
             let mut row=tg::actual(&d,v,steps,native);
             row["queue"]=json!(&queued);
             row["prior"]=json!(memory);
             let ids=d.environment().roster_identity().unwrap();
             memory.n.set(v,native,&ids,focus::Rules{wide:false,limit:if settings.wide||steps<force_len{None}else{settings.limit},..Default::default()});
             memory.w.set(v,native,&ids,focus::Rules{wide:true,limit:if !settings.wide||steps<force_len{None}else{settings.limit},..Default::default()});
             row["post"]=json!(memory);
             if row["event"]=="unknown_draw"||row["event"]=="mechanism_rng"||row["event"]=="C"{
               assert!(queued.is_empty(),"chance at {} {} {:?}",steps,row["event"],&queued);memory=Default::default()
             }
             tgsteps.push(row);
             tg::start();
            }
'''+m)
 m='            if od && !combat{\n'
 s=sub(s,m,'''            if tx && combat {
             let row=tgsteps.last_mut().unwrap();
             row["effects"]=tg::stop();
             row["after"]=json!(step_result.as_ref().ok().map(|z|hp(z.view())));
            }
'''+m)
 s=sub(s,'let episode=report.last_mut().unwrap();','let episode=report.last_mut().unwrap();if tx{episode["tg"]=json!(tgsteps);}')
 return s
