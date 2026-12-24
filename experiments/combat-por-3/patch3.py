"""Surgical overlay. Never write to the source pin or cargo cache of a parent build."""
from pobase import *
def sub(s,x,y):
 assert s.count(x)==1,(x,s.count(x));return s.replace(x,y)
def overlay(src):
 def rust(k):return (src/'src/bin'/k).read_text('utf8')
 out={'src/bin/admission.rs':(HERE/'admission.rs').read_bytes()}
 s=rust('light.rs')
 s=sub(s,'struct Options{mode:', 'struct Options{on3:bool,b:usize,mode:')
 s=sub(s,'let opt=Options{w:', '''let opt=Options{on3:c["por3"]==true,b:c["native"].as_u64().unwrap_or(192)as usize,w:''')
 s=sub(s,'let o=RUN.with_borrow(|x|x.opt);','let o=RUN.with_borrow(|x|x.opt); if o.mode==3{return wide}')
 s+='\ninclude!("admission.rs");\n'
 out['src/bin/light.rs']=s.encode()
 s=rust('routes.rs')
 s=sub(s,'cert:Certificate,opt:','pub(super) a:Admission,cert:Certificate,opt:')
 s=sub(s,"new(root:&Driver,v:View<'a>)->Self{","new(root:&Driver,v:View<'a>,ranked:&[usize])->Self{")
 s=sub(s,'let (o,plans)=RUN','let (mut o,mut plans)=RUN')
 s=sub(s,'let ctx=if o.mode==2||o.teacher||o.reduce{context(init)}else{None};','''
  let mut a=Admission{nominal:o.b,detail:o.detail,..Default::default()};
  let start=Instant::now();
  let ctx=if o.mode==2||o.mode==3||o.teacher||o.reduce{context(init)}else{None};
  a.clocks[0]=por::ns(start);
  if o.mode==3{
    assert!(o.on3 && o.b<=192 && !o.teacher && !o.reduce);
    o.mode=2;
    if let Some(c)=ctx.as_ref(){plans=propose(c,v,o,&mut a,ranked)}
    else{a.class=3;a.reason=1;}
    if a.class==3{o.mode=0}
  }else if o.on3&&o.b<192{a.class=4}''')
 s=sub(s,'Router{cert:', 'Router{a,cert:')
 s=sub(s,'if self.opt.mode!=2 && !self.opt.teacher && !self.opt.reduce{return}', 'if self.opt.mode!=2 && !self.opt.teacher && !self.opt.reduce{return}')
 s=sub(s,'pub(super) fn done(self){','''pub(super) fn done(mut self){
   if self.opt.on3{
     let mut info=self.a.report();
     info["rt"]=json!(self.stats);
     if self.opt.detail{
       info["offers"]=json!(self.plans.iter().map(|p|json!([&p.keys,p.score,p.kind])).collect::<Vec<_>>());
       info["routeLog"]=json!(self.log);
     }
     RUN.with_borrow_mut(|x|x.details.push(info));
     return
   }''')
 s=sub(s,'if self.opt.detail{self.log.push(json!([path,&order,reason]))}', 'if self.opt.detail{self.log.push(json!([path,&order,reason]))}')
 # The route list contains the approved next actions first. The gate will
 # explicitly intersect them with pending instance requests before dispatch.
 s=sub(s,'pub(super) a:Admission,cert:', 'pub(super) a:Admission,pub(super) active3:bool,cert:')
 s=sub(s,'Router{a,cert:', 'Router{a,active3:o.on3,cert:')
 s=sub(s,'self.alive=count>0;', 'self.alive=count>0;')
 s=sub(s,'alive:bool,','pub(super) alive:bool,')
 s=sub(s,'stats[1]+=(p.kind==7)','stats[1]+=(if o.on3{p.kind==17}else{p.kind==7})')
 s=sub(s,'stats[2]+=(p.kind==8)','stats[2]+=(if o.on3{p.kind==18}else{p.kind==8})')
 out['src/bin/routes.rs']=s.encode()
 s=rust('collect.rs')
 # Keep W-safe order as the prior, safety line, price inputs and post-revelation policy.
 s=sub(s,'let mut routes=light::Router::new(root,parent.1.view());', '''
    let mut routes=light::Router::new(root,parent.1.view(),&ranked);
    let hard=limit;
    let mut limit=if routes.active3{hard.min(routes.a.nominal)}else{hard};''')
 s=sub(s,'Err(shared)=>(shared.0.clone(),BranchFrame::Shared(shared)),','Err(shared)=>{routes.a.clones+=1;(shared.0.clone(),BranchFrame::Shared(shared))},')
 s=sub(s,'routes.visit(before.view(),&branch,&actions,next);','''routes.visit(before.view(),&branch,&actions,next);
            routes.a.charge(routes.alive,actions.len(),reference);''')
 s=sub(s,'if out.transitions>=limit{','''routes.a.extend(&out,reference,&mut limit,hard);
                    if out.transitions>=limit{''')
 s=sub(s,'let order=if por::cfg().mode>0', 'let mut order=if por::cfg().mode>0')
 s=sub(s,'if order.is_empty(){out.invalid+=1;stop="no_legal";break}', '''if order.is_empty(){out.invalid+=1;stop="no_legal";break}
                    if routes.a.sparse(){
                      if reference {
                        if routes.alive {order=por::rank(after.view(),3,&actions)}
                        let n=order.len();
                        order=(0..n).filter_map(|j|if j==0||routes.priority(&actions,order[j]){Some(order[j])}else{None}).collect();
                        routes.a.held+=n-order.len();
                      }else{routes.route_gate(&actions,&mut order,false);}
                      if order.is_empty(){stop="nomination_stop";break}
                    }''')
 s=sub(s,'let t=Instant::now();let parent=Rc::new((branch.clone(),after));','routes.a.clones+=1;let t=Instant::now();let parent=Rc::new((branch.clone(),after));')
 s=sub(s,'if routes.scheduled(&actions,other){queue.push_front(other_node)}else{queue.push_back(other_node)}','''if routes.a.sparse() {
                               assert!(routes.priority(&actions,other));
                               routes.a.forks+=1;queue.push_back(other_node);
                            }else if routes.scheduled(&actions,other){queue.push_front(other_node)}else{queue.push_back(other_node)}''')
 s=sub(s,'routes.observe_stop(&actions,stop);','''routes.observe_stop(&actions,stop);
        if out.root_tried<out.legal && !queue.is_empty(){routes.a.extend(&out,false,&mut limit,hard);}''')
 s=sub(s,'if state.is_some() && exact[i]==state{equivalent=true;break}', '''if state.is_some() && exact[i]==state{
                    equivalent=true;
                    if routes.a.detail{routes.a.merged.push(json!([actions,i]));}
                    break}''')
 s=sub(s,'routes.label(&actions,out.choices.len(),state.is_some());','routes.link(&actions,out.choices.len());routes.label(&actions,out.choices.len(),state.is_some());')
 s=sub(s,'routes.done();out.frontier_pending', '''if routes.active3{
        let g=&routes.a;
        assert_eq!(out.transitions,g.extra+g.root_safety+g.primary+g.rescue+g.fallback+g.wide+g.plans);
        assert!(out.transitions<=hard&&g.extra<=g.credit);
        if hard>=192 && out.transitions<192 {assert_eq!(out.root_tried,out.legal)}
    }
    routes.done();out.frontier_pending''')
 s=sub(s,'por::start(steps as u64,entry_step as u64,v);','''let decision_timer=Instant::now();
            por::start(steps as u64,entry_step as u64,v);''')
 s=sub(s,'por::end(&log,!queued.is_empty(),native,baseline);','''if job["por"]["por3"]==true{
                log["elapsed3"]=json!(por::ns(decision_timer));
            }
            por::end(&log,!queued.is_empty(),native,baseline);''')
 out['src/bin/collect.rs']=s.encode()
 return out
