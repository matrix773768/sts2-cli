// A demand concerns a public target window, never a promise of a future draw.
// A single use is a fresh one-action competitor. Neither deck order nor a
// physical trajectory is saved in Memory.
use spire_engine::public::{Board,CardFact};
#[derive(Default)]
pub(super) struct Memory {
    pending:Vec<Value>, issued:usize, from:usize, born:u32,
}

fn resolve(root:&Driver,v:View,step:usize,plans:&[Plan],a:usize,out:&[Vec<i32>],book:&[Vec<Trail>],
    salt:u64,s:&Value,m:&mut Memory,path:&mut Vec<usize>)->Option<Value>{
    let turn=v.combat?.turn;
    if !m.pending.is_empty(){
        let start=m.from;let born=m.born;
        let eligible=|u:&Value|u["until"].as_u64().unwrap()>=turn as u64&&target_live(v.combat.unwrap(),u);
        let pending=std::mem::take(&mut m.pending);
        let mut e=json!({"phase":"future","from":start,"born":born,"turn":turn,"committed":path,
                         "incumbent":describe(v,path[0])});
        let Some((j,k))=bind_use(v,&pending)else{
            m.pending=pending.into_iter().filter(eligible).collect();
            e["state"]=json!(if m.pending.is_empty(){"cancel"}else{"wait"});
            e["remaining"]=json!(m.pending.len());
            return Some(e);
        };
        let rival=Plan{path:vec![j],prior:0.,source:-3};
        let redundant=plans.iter().any(|p|p.path[0]==j);
        let equal=describe(v,path[0])==describe(v,j)&&match (v.menu[path[0]],v.menu[j]){
            (PlayCard{hand_idx:x,..},PlayCard{hand_idx:y,..})=>v.combat?.hand[x]==v.combat?.hand[y],_=>false
        };
        e["use"]=pending[k].clone();e["suggestion"]=json!(describe(v,j));
        e["repeated_lead"]=json!(redundant);e["legal"]=json!(j);e["slot"]=json!(k);
        if equal{e["state"]=json!("already");return Some(e)}
        let (ok,check)=compare_new(root,v,&plans[a],&rival,&[],salt,s,true);
        if ok{*path=rival.path}
        e["state"]=json!(if ok{"accept"}else{"refuse"});
        e["confirm"]=check;e["committed"]=json!(path);
        return Some(e);
    }
    if step==0&&s["mode"]=="force"{
        let f=&s["package"];
        let j=f["b"].as_u64().unwrap()as usize;
        assert!(f["a"]==a&&f["aa"]==json!(plans[a].path)&&f["bb"]==json!(plans[j].path));
        if s["early"]==true{*path=plans[j].path.clone()}
        if s["advice"]==true{
            m.pending=f["uses"].as_array().unwrap().clone();m.from=step;m.born=turn;
        }
        return Some(json!({"phase":"force","committed":path,"turn":turn,"package":f}))
    }
    if book.is_empty(){return None}
    m.issued+=1;m.from=step;m.born=turn;
    let mut e=json!({"phase":"discover","turn":turn,"committed":path,"index":m.issued});
    let Some((j,uses,d))=offer(root,v,plans,a,out,book,salt,s)else{
        e["state"]=json!("empty");return Some(e)
    };
    let threshold=s["minimum"].as_i64().unwrap_or(i64::MIN);
    let gate=d["score"].as_i64().unwrap()>=threshold;
    e["discovery"]=d;
    if !gate{e["state"]=json!("screened");return Some(e)}
    let (ok,check)=compare_new(root,v,&plans[a],&plans[j],&uses,salt,s,false);
    e["confirm"]=check;
    e["state"]=json!(if ok{"buy"}else{"pass"});
    if ok&&s["mode"]!="scan"{
        *path=plans[j].path.clone();e["committed"]=json!(path);
        m.pending=uses.clone();
    }
    if s["detail"]==true{
        let mut steps=0;let mut replay=vec![];
        for k in 0..out[a].len(){
            if let Some(g)=quote(root,v,stream(salt,k,0),&[(&plans[a],&uses),(&plans[j],&uses)],&mut steps){
                replay.push(json!([k,[out[a][k],out[j][k],g[0][0],g[1][0]],g[0][1],g[1][1]]));
            }else{break}
        }
        e["replay"]=json!({"steps":steps,"rows":replay});
    }
    Some(e)
}

fn u(h:i32)->i32{if h>0{h+46}else{0}}
fn stream(salt:u64,k:usize,domain:u64)->u64{
    mix((salt^domain).wrapping_add((k as u64+1).wrapping_mul(0x9e3779b97f4a7c15)))
}
fn quote(root:&Driver,v:View,seed:u64,cells:&[(&Plan,&[Value])],steps:&mut usize)->Option<Vec<[i32;2]>>{
    let mut d=Driver::from_environment(root.environment().paired_world(seed));
    let f=d.observe();let q=f.view();
    if q.combat!=v.combat||q.menu!=v.menu||q.masked!=v.masked||q.run.deck!=v.run.deck{return None}
    let mut out=vec![];
    for &(p,uses) in cells{
        let mut hit=0;
        let h=simulate(d.clone(),f.clone(),p,112,steps,None,(!uses.is_empty()).then_some(uses),&mut hit);
        por::forget();
        out.push([h?,hit as i32]);
    }
    Some(out)
}
const BUY:u64=0xa98476c4fc7733d9;
const SPEND:u64=0x51c0d4e90a84c821;
fn compare_new(root:&Driver,v:View,a:&Plan,b:&Plan,uses:&[Value],salt:u64,
               s:&Value,future:bool)->(bool,Value){
    let mut rows=vec![];let mut steps=0;
    let n=num_r(s,"votes",8);let domain=if future{SPEND}else{BUY};
    let triple=!future&&s["triple"]!=false;
    let mut cells=vec![(a,&[][..]),(b,uses)];
    if triple{cells.push((a,uses))}
    for k in 0..n{
        let Some(row)=quote(root,v,stream(salt,k,domain),&cells,&mut steps)else{break};
        rows.push(row);
    }
    let mut checks=vec![];let mut ok=rows.len()==n;
    if ok{
        let data=|i:usize|rows.iter().map(|r|r[i][0]).collect::<Vec<_>>();
        let bb=data(1);let wins=|x:&Vec<i32>|x.iter().filter(|&&h|h>0).count();
        for j in [0,2].into_iter().take(if triple{2}else{1}){
            let aa=data(j);
            let (diff,se)=delta(&bb,&aa,46.);
            let fee=s[if future{"late"}else{"margin"}].as_f64().unwrap_or(0.6)+se*s["z"].as_f64().unwrap_or(0.2);
            let w=wins(&bb)as i32-wins(&aa)as i32;
            ok &= diff>fee && (s["protect"]!=true||w>=0);
            checks.push(json!([diff,se,fee,w]));
        }
    }
    (ok,json!({"domain":domain,"n":n,"steps":steps,"rows":rows,"checks":checks,"ok":ok}))
}
fn related(m:&Mark,other:&Trail)->(i32,bool,i32){
    let same=|p:&&Mark|p.turn==m.turn&&m.target==p.target&&m.enemy==p.enemy&&p.card==m.card;
    let near=other.marks.iter().filter(same).min_by_key(|x|x.free.abs_diff(m.free));
    let change=near.map_or(0,|p|if m.damage(){p.left-m.left}else{m.debt-p.debt});
    let scarce=near.is_none();
    let impact=if m.damage(){
        let d=m.left-m.card.damage;
        if d<=0{16}else if d<=6{11}else if d<=14{5}else{1}
    }else{m.debt.min(m.card.block).max(0)+3};
    (change.clamp(-8,10)+5*i32::from(scarce)+impact+m.paid.min(13)+m.debt.clamp(0,8)
     +6*i32::from(m.hp<=m.debt)+2*i32::from(m.free>0),scarce,change)
}
#[derive(Clone,Copy)]
struct Point{j:usize,k:usize,idx:usize,score:i64,rare:bool,change:i32}
fn offer(root:&Driver,v:View,plans:&[Plan],a:usize,out:&[Vec<i32>],book:&[Vec<Trail>],
         salt:u64,s:&Value)->Option<(usize,Vec<Value>,Value)>{
    let turn=v.combat?.turn;
    let style=s["style"].as_str().unwrap_or("link");
    let one=style=="single";let flex=s["flex"]==true;
    let mut pool=vec![];let mut clock=0;
    for j in 0..book.len(){
        if j==a||plans[j].path==plans[a].path{continue}
        for k in 0..if one{1}else{book[j].len()}{
            for (idx,m) in book[j][k].marks.iter().enumerate(){
                if m.turn<turn+num_r(s,"delay",1)as u32{continue}
                let (mut val,rare,change)=related(m,&book[a][k]);
                let support=if one{0}else{book[j].iter().filter(|r|r.marks.iter().any(|x|
                    x.turn==m.turn&&x.target==m.target&&x.card==m.card&&x.enemy==m.enemy)).count() as i32};
                val+=support+if out[j][k]==0{3}else{0};
                let rnd=(mix(salt^((j*100000+k*1000+idx)as u64))%1000000)as i64;
                let score=match style{
                    "random"=>rnd,
                    "next"=>rnd-1000000*(m.at as i64),
                    _=>rnd+1000000*(val as i64),
                };
                pool.push(Point{j,k,idx,score,rare,change});
            }
        }
    }
    if pool.is_empty(){return None}
    let count=pool.len();
    pool.sort_by_key(|q|std::cmp::Reverse(q.score));
    let mut tries=vec![];let mut best=None;let mut max=i32::MIN;
    let mut used=vec![];
    for &p in &pool{
        if used.contains(&p.j){continue}
        used.push(p.j);
        let j=p.j;let k=p.k;let m=&book[j][k].marks[p.idx];
        let mut uses=vec![m.instruction(flex)];
        let mut marks=vec![json!([k,m.trace(),p.rare,p.change,p.score])];
        let mut cols=vec![];let mut sums=[0;4];
        // One same-setup alternative from a different pilot ticket. Retry even
        // when neither the early change nor the first repair was profitable.
        if num_r(s,"uses",2)>1{
            if let Some(y)=pool.iter().find(|y|{
                if y.j!=j||(!one&&y.k==k){return false}
                let t=&book[j][y.k].marks[y.idx];
                (t.card!=m.card||t.target!=m.target||t.turn!=m.turn)&&
                (t.target==m.target||s["varied"]==true)
            }){
                let t=&book[j][y.k].marks[y.idx];
                uses.push(t.instruction(flex));
                marks.push(json!([y.k,t.trace(),y.rare,y.change,y.score]));
            }
        }
        for l in 0..num_r(s,"replay",2){
            let ix=if one{k}else if l<marks.len(){marks[l][0].as_u64()? as usize}else{(k+l)%out[a].len()};
            let n=if l==0{1}else{uses.len()};
            let Some(g)=quote(root,v,stream(salt,ix,0),&[(&plans[a],&uses[..n]),(&plans[j],&uses[..n])],&mut clock)else{break};
            let grid=[out[a][ix],out[j][ix],g[0][0],g[1][0]];
            for h in 0..4{sums[h]+=u(grid[h])}
            cols.push(json!([ix,n,grid,g[0][1],g[1][1]]));
        }
        let score=2*(sums[3]-sums[0])+(sums[3]-sums[1]).clamp(-35,35)+(sums[3]-sums[2]).clamp(-10,10);
        let valid=cols.len()==num_r(s,"replay",2);
        if valid&&score>max{
            max=score;best=Some((j,uses.clone(),tries.len()));
        }
        tries.push(json!({"j":j,"uses":uses,"marks":marks,"cols":cols,"score":score,"complete":valid}));
        if used.len()>=num_r(s,"short",3){break}
    }
    let (j,uses,idx)=best?;
    let package=json!({"a":a,"b":j,"uses":uses,"aa":&plans[a].path,"bb":&plans[j].path});
    Some((j,uses,json!({"package":package,"style":style,"pool":count,"choices":tries,
            "pick":idx,"steps":clock,"score":max,"action_a":describe(v,plans[a].path[0]),
            "action_b":describe(v,plans[j].path[0])})))
}
fn num_r(x:&Value,k:&str,alt:usize)->usize{
    x[k].as_u64().map_or(alt,|n|n as usize)
}
fn can_scan(step:usize,s:&Value,m:&Memory)->bool{
    if !m.pending.is_empty(){return false}
    match s["mode"].as_str(){
        Some("whole")=>m.issued<num_r(s,"limit",2)&&step<num_r(s,"end",28)&&step>=m.from,
        Some("scan"|"one")=>step==0,
        _=>false
    }
}
fn gap(b:&Board)->i32{
    b.enemies.iter().filter(|e|e.hp>0).filter_map(|e|e.attack).map(|(d,n)|d.max(0)*n as i32).sum::<i32>()-b.block
}
fn describe(v:View,a:usize)->String{
    let b=v.combat.unwrap();
    match v.menu[a]{
        PlayCard{hand_idx,target}=>{
            let c=&b.hand[hand_idx];
            format!("{}+{}@{}->{target:?}",c.kind,c.level,c.cost)
        }
        other=>format!("{other:?}")
    }
}
#[derive(Clone)]
struct Mark {
    card:CardFact, target:Option<usize>, enemy:String, max:i32, left:i32,
    hp:i32, debt:i32, nrg:i32, paid:i32, turn:u32, at:usize, free:usize, reveals:usize,
    first:String, lead:usize, action:usize,
}
impl Mark {
    fn damage(&self)->bool {self.card.damage>0&&self.target.is_some()}
    fn instruction(&self,flex:bool)->Value{
        let cut=if self.damage(){self.left.max(self.card.damage).max(1)+if flex{12}else{3}}else{0};
        let debt=if self.damage(){-999}else{1};
        json!({"card":&self.card,"target":self.target,"enemy":&self.enemy,"max":self.max,
               "min":self.turn,"until":self.turn+u32::from(flex),"cut":cut,"debt":debt})
    }
    fn trace(&self)->Value{
        json!({"old":self.first,"index":self.at,"turn":self.turn,"free":self.free,
               "reveal":self.reveals,"lead":self.lead,"action":self.action,"hp":self.hp,
               "threat":self.debt,"energy":self.nrg,"left":self.left,"lost":self.paid})
    }
}
#[derive(Default)]
struct Trail{marks:Vec<Mark>,last:i32,t:u32}
impl Trail {
    fn capture(&mut self,v:View,first:usize,i:usize,start:u32,free:usize,reveals:usize){
        let b=v.combat.unwrap();self.last=b.hp;self.t=b.turn;
        if b.turn>start+2||b.choice.is_some()||self.marks.len()>=28{return}
        let debt=gap(b);
        let mut seen=Vec::new();
        let prior=if let PlayCard{hand_idx,target}=v.menu[first]{Some((&b.hand[hand_idx],target))}else{None};
        for (a,&action) in v.menu.iter().enumerate(){
            if a==first||Some(a)==v.masked{continue}
            let PlayCard{hand_idx,target}=action else{continue};
            let c=&b.hand[hand_idx];let ix=target.map(|j|j as usize);
            if c.cost<0||c.cost>b.energy||prior==Some((c,target)){continue}
            if !(c.damage>0&&ix.is_some()||c.block>0&&debt>0&&ix.is_none()){continue}
            if seen.contains(&(c,target)){continue}
            let (enemy,max,left)=if let Some(j)=ix{
                let Some(e)=b.enemies.get(j)else{continue};
                if e.hp<=0{continue}
                (e.kind.clone(),e.max_hp,e.hp+e.block)
            }else{(String::new(),0,0)};
            seen.push((c,target));
            self.marks.push(Mark{card:c.clone(),target:ix,enemy,max,left,hp:b.hp,debt,nrg:b.energy,
                paid:0,turn:b.turn,at:i,free,reveals,first:describe(v,first),lead:first,action:a});
            if seen.len()>=5{break}
        }
    }
    fn wound(&mut self,hp:i32){
        if self.last>hp{
            let t=self.t;
            for m in self.marks.iter_mut().rev(){
                if m.turn!=t{break}
                m.paid+=self.last-hp;
            }
        }
        self.last=hp;
    }
}
// Match the complete public instance description. Equal copies are fungible.
// Slot and name plus max HP identify a target class, not a hidden entity ID.
fn target_live(b:&Board,u:&Value)->bool{
    let Some(t)=u["target"].as_u64()else{return u["target"].is_null()};
    b.enemies.get(t as usize).is_some_and(|e|e.hp>0&&u["enemy"]==e.kind&&u["max"]==e.max_hp)
}
fn bind_use(v:View,uses:&[Value])->Option<(usize,usize)>{
    let b=v.combat?;
    if b.choice.is_some()||b.hand.len()>10{return None}
    for (k,u) in uses.iter().enumerate(){
        if u["min"].as_u64()?>b.turn as u64||u["until"].as_u64()?<b.turn as u64||!target_live(b,u){continue}
        if (gap(b)as i64)<u["debt"].as_i64()?{continue}
        let t=u["target"].as_u64().map(|j|j as usize);
        if let Some(j)=t{
            let e=&b.enemies[j];
            if u["cut"].as_i64().is_some_and(|cut|cut>0&&(e.hp+e.block)as i64>cut){continue}
        }
        for (a,&action) in v.menu.iter().enumerate(){
            if Some(a)==v.masked{continue}
            // Suggestions are card-only. Potions, including shifted slots, fail closed.
            if let PlayCard{hand_idx,target}=action{
                if target.map(|j|j as usize)!=t{continue}
                let c=b.hand.get(hand_idx)?;
                if c.cost>=0&&c.cost<=b.energy&&u["card"]["kind"]==c.kind&&u["card"]==json!(c){return Some((a,k))}
            }
        }
    }
    None
}
