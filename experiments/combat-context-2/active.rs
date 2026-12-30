// No trajectory cross-talk. This object exists for one public decision.
struct TargetCX{root:usize,k:usize,range:(f64,f64),score:f64,detail:serde_json::Value}
impl Search2<'_>{
 fn cx_account(&self)->serde_json::Value{
    use serde_json::json;
    let mut totals=vec![];
    for a in &self.nodes[0].acts{
        let (mut p,mut g,mut actual,mut proxy)=(0.,0.,0.,0.);
        for q in &a.kids{
            let mass=q.law.t.physical;let gap=q.law.p-mass;
            assert!(mass>=0.&&gap>=-1e-10);
            p+=mass;g+=gap;
            let y=self.value(q);
            actual+=mass*(q.law.t.via+y);
            proxy+=gap*(q.law.t.via+q.init+(y-q.init).clamp(-3000.,3000.));
        }
        if a.open(){
            assert!((p+g-1.).abs()<1e-7);
            assert!((a.v-actual-proxy-a.f.spent as f64*1000.).abs()<1e-4)
        }
        totals.push(json!([a.v,p,g,actual,proxy,a.f.spent,a.kids.len()]));
    }
    json!(totals)
 }
 fn cx_list(&self,mode:u64,detail:bool)->(Vec<TargetCX>,serde_json::Value){
    use serde_json::{json,Value as V};
    let root=&self.nodes[0];let (best,runner,_)=root.order();
    let mut choices=vec![];let mut catalog=vec![];
    let pool=self.pool12.as_ref().unwrap();
    for (j,a)in root.acts.iter().enumerate(){
        let gap=if j==best{root.acts[runner].v-a.v}else{a.v-root.price()};
        let m=(gap/1000.).max(0.);
        let mut sources:Vec<V>=vec![];
        let mut src_keys=vec![];
        let mut candidates=vec![];
        let mut nshallow=0;let mut end=0;
        for (k,q)in a.kids.iter().enumerate(){
            if q.link==NIL{end+=1;continue}
            let n=&self.nodes[q.link];
            let needs=n.acts.iter().filter(|x|x.need()).count();
            if needs==0&&n.acts.iter().any(Move2::open){
                if sources.len()<3{
                    let z=self.token_cx(q,a.f.spent as f64,true);
                    if !z["pub"]["h"].as_array().unwrap().is_empty()&&!sources.iter().any(|v|v["pub"]["h"]==z["pub"]["h"]){
                        sources.push(z);src_keys.push(k)
                    }
                }
            }else if needs>0&&n.lo+1e-8<n.hi{
                nshallow+=1;
                if a.lo<=root.hi+1e-6&&n.d<self.cfg.depth{candidates.push((k,needs))}
            }
        }
        if mode==8{
            for u in &mut sources{
                let v=u["bills"].as_array_mut().unwrap();
                v.rotate_left(1);
                let ix=(0..v.len()).min_by(|&i,&j|v[i].as_f64().unwrap().total_cmp(&v[j].as_f64().unwrap())).unwrap();
                u["chosen"]=json!(ix);
            }
        }
        catalog.push(json!([j,sources.len(),nshallow,end,src_keys,if detail{json!(&sources)}else{V::Null}]));
        for (k,unpaid)in candidates{
            let q=&a.kids[k];let weight=q.law.t.physical;
            if weight<1e-13{continue}
            let n=&self.nodes[q.link];let prior=(n.price()-q.init)*0.001;
            let x=self.token_cx(q,a.f.spent as f64,false);
            let usable=!sources.is_empty()&&!x["pub"]["h"].as_array().unwrap().is_empty()&&
                    !sources.iter().any(|z|z["pub"]["h"]==x["pub"]["h"]);
            let fit=if usable{sources.iter().map(|s|s["deep"].as_f64().unwrap()-0.5*s["base"].as_f64().unwrap()).sum::<f64>()/sources.len()as f64-0.0005*q.init}else{0.};
            let call=usable&&(matches!(mode,5..=9)||detail);
            let (head,loss,pick,vector)=if call{context::forecast(&x,&sources,mode==9)}
                else{(0.,0.,x["first"].as_u64().unwrap()as usize,vec![])};
            let predict=(fit+head).max(-0.001*q.init);
            let sign=if j==best{1.}else{-1.};
            let cost=(unpaid as f64).sqrt();
            let value=if usable{sign*(predict-prior)}else{0.};
            let bias=1.+0.5*m;
            let ranked=match mode{
                4|5=>value.max(0.),
                6=>loss,
                7..=9=>value.max(0.)+loss*0.65,
                _=>0.
            };
            let score=(weight*(1.+ranked)/bias+(weight*ranked-m).max(0.))/cost;
            let part=n.acts.iter().filter(|v|v.open()).count();
            let data=json!([weight,m,unpaid,part,usable,prior,fit,predict,loss,pick,vector,if detail{x}else{V::Null}]);
            choices.push(TargetCX{root:j,k,range:(0.,0.),score,detail:data});
        }
        if let Some(g)=pool.gaps.get(&(a.f.path as usize)){
            for &(l,h,k)in g{
                if h-l<1e-10||a.lo>root.hi+1e-6{continue}
                let q=&a.kids[k];
                let dispersion=((q.law.t.via+q.init+1000.*a.f.spent as f64-a.v)/1000.).abs().min(25.);
                let score=(h-l)*(1.+dispersion/12.)/(1.+m*0.5);
                choices.push(TargetCX{root:j,k,range:(l,h),score,detail:json!([h-l,m,dispersion])});
            }
        }
    }
    (choices,json!(catalog))
 }
 fn cx_order(&mut self,lanes:&mut[Track2],mode:u64)->bool{
    use serde_json::{json,Value as V};
    let detail=opt_d("CTX2_DETAIL",0)>0;
    let mut orders=vec![];
    let mut proceed=true;
    for k in 0..opt_d("CTX2_NUMBER",1).min(4){
        let timer=Instant::now();
        if self.can().is_none(){break}
        let before=self.cx_account();let mark=self.z.fuel;
        let snap=json!([self.nodes.len(),self.states.len(),self.menus.len(),self.z.commits,self.z.pops,mark,self.stop,
            self.nodes[0].win,lanes.iter().map(|t|(t.todo.len(),t.used,t.todo.peek().map(|x|x.0))).collect::<Vec<_>>()]);
        let (jobs,src)=self.cx_list(mode,detail);
        let force=opt_d("CTX2_FIX",0)as usize;
        let selected=if force!=0{assert!(force<=jobs.len());Some(force-1)}
         else if mode<=2{None}else{
             (0..jobs.len()).filter(|&j|if mode==10{jobs[j].range.1>0.}else{jobs[j].range.1==0.})
                .max_by(|&i,&j|jobs[i].score.total_cmp(&jobs[j].score))
         };
        let list=jobs.iter().enumerate().filter(|(i,_)|detail||Some(*i)==selected).map(|(i,v)|
            json!([i,v.root,v.k,v.range,v.score,v.detail])).collect::<Vec<_>>();
        let mut entry=json!({"snap":snap,"before":before,"records":src,"size":jobs.len(),"table":list,"order":selected});
        entry["select_ns"]=json!(timer.elapsed().as_nanos());
        let Some(slot)=selected else{orders.push(entry);proceed=mode!=2;break};
        // Order has been sealed locally. Only now may the transition engine execute the probe.
        let item=&jobs[slot];let j=item.root;let t=item.k;
        let nodes=self.nodes.len();let mut count=0;let mut opened=vec![];
        let mut hit=V::Null;
        let work=Instant::now();
        if item.range.1>0.{
            let r=item.range.0+(item.range.1-item.range.0)*0.50287;
            let old=self.nodes[0].acts[j].kids[t].law.p;
            if self.cut_d(j,r).is_some(){
                let a=&self.nodes[0].acts[j];let row=a.kids.last().unwrap();
                assert!((old-a.kids[t].law.p-row.law.p).abs()<1e-8);
                hit=json!([r,old,a.kids[t].law.p,row.law.t.physical,row.law.p,row.law.t.via,row.init]);
                self.publish(lanes,nodes,None);count=1;
            }else{proceed=false}
        }else{
            let id=self.nodes[0].acts[j].kids[t].link;
            for m in 0..self.nodes[id].acts.len(){
                if !self.nodes[id].acts[m].need(){continue}
                let n=self.nodes.len();
                if self.expand(id,m).is_none(){
                    // The fork stops immediately after a rollback. Nothing can read its abandoned cache.
                    self.undo(nodes,opened);proceed=false;break
                }
                opened.push((id,m));count+=1;
                self.publish(lanes,n,Some((id,m)));
            }
            if proceed{
                lanes[j].todo.retain(|&(_,Reverse((i,m,z)))|i!=id||z!=NIL||self.nodes[id].acts[m].need());
                let a=&self.nodes[0].acts[j];
                hit=self.token_cx(&a.kids[t],a.f.spent as f64,true);
            }
        }
        let after=self.cx_account();
        if !proceed{assert_eq!(before,after)}
        let delta=self.z.fuel-mark;lanes[j].used+=delta;
        entry["paid"]=json!([proceed,count,delta,work.elapsed().as_nanos()]);
        entry["hit"]=hit;entry["after"]=after;entry["leading"]=json!(self.nodes[0].win);
        orders.push(entry);
        if !proceed||k==3{break}
    }
    self.note_ss=json!({"orders":orders});
    proceed
 }
}
