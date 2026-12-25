
// Native acceleration. Equal JSON encodings necessarily share the same sketch,
// but sharing a sketch proves nothing. Keep original indices and run both exact
// parent tests (Value equality and CombatState equality) on collision. Keep all
// ambiguous rows, prior order, original C batches and exact tie behavior.
#[derive(Default)]
pub(super) struct Registry {
    groups:std::collections::HashMap<u64, Vec<Vec<usize>>>,
    tests:u64,states:u64,rows:u64,
}
fn small(x:&Value)->u64{x.as_i64().unwrap_or(0) as u64}
fn signature(x:&Value)->u64{
    let mut h=small(&x["hp"]).wrapping_mul(517)^small(&x["block"]);
    let mut m=|n:u64|h=h.wrapping_mul(0x9e3779b185ebca87).rotate_left(7)^n;
    for s in ["potions","discard","powers","hand","exhaust"]{
        m(x[s].as_array().map_or(0,|p|p.len())as u64)
    }
    if let Some(es)=x["enemies"].as_array(){
        for e in es{
            m(small(&e["hp"]));m(small(&e["block"]));
            if let Some(v)=e["powers"].as_array(){for t in v{m(small(&t[1]))}}
        }
    }
    h
}
impl Registry{
    pub(super) fn classify(&mut self,key:&Value,state:&Option<sts2_core::CombatState>,menu:&[Value],native:&[Option<sts2_core::CombatState>])->(bool,bool){
        self.rows+=1;
        let bucket=self.groups.entry(signature(key)).or_default();
        for subset in bucket.iter_mut(){
            self.tests+=1;
            if menu[subset[0]]["end"]!=*key{continue}
            if state.is_some(){
                for &i in subset.iter(){
                    self.states+=1;
                    if native[i]==*state{return(true,false)}
                }
            }
            subset.push(menu.len());return(false,true)
        }
        bucket.push(vec![menu.len()]);(false,false)
    }
    pub(super) fn meter(&self)->[u64;4]{[self.rows,self.tests,self.states,self.groups.len()as u64]}
}
#[derive(Default)]
pub(super) struct Agenda{
    student:AlternativeBank,
    regular:std::collections::VecDeque<Frontier>,
    focus:std::collections::VecDeque<Frontier>,
    reserve:std::collections::VecDeque<Frontier>,
    serve:usize,staged:[usize;3],paid:[usize;3],
}
impl Agenda {
    pub(super) fn len(&self)->usize{self.student.pending()+self.regular.len()+self.focus.len()+self.reserve.len()}
    pub(super) fn stats(&self)->Value{json!([self.staged,self.paid,self.len()])}
    pub(super) fn push(&mut self,node:Frontier,method:usize,rank:usize,base:&Origin,trace:bool){
        if matches!(method,13..=18|20..=27){self.student.push(node,method,base,trace);return}
        let v=node.parent.1.view();let a=v.menu[node.next];let b=v.combat.unwrap();
        let discard=matches!(a,DiscardPotion{..});
        let drink=matches!(a,DrinkPotion{..});
        let choice=b.choice.is_some();
        let play=matches!(a,PlayCard{..});
        let stop=matches!(a,EndTurn);
        let key=match method{
            5=>if discard{2}else{1},
            6=>if discard||drink{2}else{1},
            8|10=>{
                if discard||drink&&rank>1{2}
                else if choice&&rank<=3 || play&&rank==1 || stop&&b.energy==0{0}
                else{1}
            },
            9=>{
                if discard||drink{2}
                else if choice||stop||play&&(b.energy<=1 || b.hand.len()<=2){0}
                else{1}
            },
            11=>{
                if discard||drink||stop&&b.energy>0{2}
                else if play&&rank<=2||choice&&rank<=2{0}
                else{1}
            },
            _=>1,
        };
        self.staged[key]+=1;
        match key{
            0=>self.focus.push_back(node),
            2=>self.reserve.push_back(node),
            _=>self.regular.push_back(node)
        }
    }
    pub(super) fn pop(&mut self,keep:bool)->Frontier{
        if self.student.pending()>0{return self.student.pop(keep)}
        // All root actions retain their original priority, including potions. Only
        // children compete here. The postponed lane keeps one slot per twelve visits.
        self.serve+=1;
        if !self.reserve.is_empty()&&(self.serve%12==0||self.regular.is_empty()&&self.focus.is_empty()){
            self.paid[2]+=1;return self.reserve.pop_front().unwrap()
        }
        if !self.focus.is_empty()&&(self.serve%3!=0||self.regular.is_empty()){
            self.paid[0]+=1;return self.focus.pop_front().unwrap()
        }
        self.paid[1]+=1;self.regular.pop_front().unwrap()
    }
    pub(super) fn feedback(&mut self)->Value{
        let a=&mut self.student;
        json!({"scored":a.serial.len(),"pulled":a.done,"ranked":a.ranked_count,"setup_ns":a.cost,"trace":std::mem::take(&mut a.trace)})
    }
    pub(super) fn finish(self,queue:&mut std::collections::VecDeque<Frontier>){
        queue.extend(self.student.serial.into_iter().flatten());
        queue.extend(self.regular);queue.extend(self.focus);queue.extend(self.reserve)
    }
}
