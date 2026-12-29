//! Open representation. The only objects exported to Search2 are priced
//! fragments, probability rows and sampled endpoints. No action selector.
use super::*;
use kernel9::*;
const DEATH:f64=128.;
pub struct Fragment{
 pub before:Position,pub op:Binding,pub seq:Vec<usize>,pub base:f64,pub terminal:bool,
 pub hp:u8,pub random:bool,
}
pub struct Store{
 pub w:Work, pub states:Vec<Position>, pub fronts:Vec<Fragment>,
 pub exact:usize,pub approx:usize,pub residual:f64,pub atoms:usize,pub steps:usize,
 pub laws:Vec<V>,pub risk:Vec<Vec<i64>>,pub trace:bool
}
pub struct Row{pub id:usize,pub p:f64,pub via:f64,pub turn:bool}
pub fn hp(p:&Position)->u8{
 if p.s.is_over&&!p.s.player_won{0}else{p.s.player.current_hp.clamp(0,255)as u8}
}
fn absolute(p:&Position)->f64{assert!(p.s.is_over);p.spent+if p.s.player_won{0.}else{DEATH}}
fn entry(b:&Board,o:Action)->(&str,i32){match o{
 Action::EndTurn=>("end",-1),Action::PlayCard{hand_idx,target}=>(&b.hand[hand_idx].kind,target.map_or(-1,|x|x as i32)),
 Action::DrinkPotion{potion_slot,target}=>(por9::potion(b,potion_slot),target.map_or(-1,|x|x as i32)),_=>( "choice",-1)
}}
fn mix(mut a:u64)->u64{
 a=(a^(a>>30)).wrapping_mul(0xbf58476d1ce4e5b9);
 a=(a^(a>>27)).wrapping_mul(0x94d049bb133111eb);
 a^(a>>31)
}
fn rank(x:u64)->f64{((mix(x)>>11)as f64+0.25)*(1./9007199254740992.)}
impl Store{
 pub fn new(p:Position,inspect:bool,trace:bool,closed:bool)->Self{
    Store{states:vec![p],w:Work{inspect,trace,closed,..Work::default()},fronts:vec![],
        exact:0,approx:0,residual:0.,atoms:0,steps:0,laws:vec![],risk:vec![],trace}
 }
 pub fn prices(&mut self,id:usize,root:bool)->Res<std::ops::Range<usize>>{
    let start=self.fronts.len();
    let p=&self.states[id];
    let initial=menu(&p.s);let view=board(&p.s);
    if initial.is_empty(){return Err("empty menu".into())}
    let width=if root{15}else{3};
    let order=por12::list(&view,&initial,&[]);
    let mut starts=vec![(order[0],0)];
    for style in 1..=2{starts.push((por9::choices(&view,&initial,style)[0],style))}
    for &j in &order{starts.push((j,0))}
    let mut seen=HashSet::new();
    for (j,style) in starts{
        if self.fronts.len()-start>=width{break}
        if style==0&&self.fronts[start..].iter().any(|a|a.seq[0]==j){continue}
        if matches!(initial[j].run,Action::DiscardPotion{..})&&initial.len()>1{continue}
        let mut cur=p.clone();let mut path=vec![];
        let mut op=initial[j].clone();let mut b=view.clone();
        loop{
            path.push(op.index);
            let y=edge(&mut self.w,&cur,&op,None,0.)?;
            let end=y.stop.is_none()&&y.pos.s.is_over;
            let choice=y.pos.s.pending_choice.is_some();
            if end||choice||y.stop.is_some()||path.len()>=11||matches!(op.run,Action::EndTurn|Action::CombatResolveChoice{..}|Action::CombatResolveChoiceTakeFirst{..}){
                if !seen.insert(path.clone()){break}
                let kind=if end{"terminal"}else{y.stop.unwrap_or(if choice{"choice"}else{"turn"})};
                let base=if end{absolute(&y.pos)}else{
                    if y.pos.s.is_over{return Err("terminal at unresolved boundary".into())}
                    let (src,target)=entry(&b,op.run);let clock=Instant::now();
                    let net=nn9::price(&y.pos.s,kind,src,target,if kind=="draw"{y.law.due.max(1)}else{-1});
                    self.w.net_ns+=ns(clock);self.w.network+=1;self.w.fuel+=99;
                    y.pos.spent+net.0.max(0.)+DEATH*net.1.clamp(0.,1.)
                };
                self.fronts.push(Fragment{before:cur,op,seq:path,base,terminal:end,hp:hp(&y.pos),random:y.stop.is_some()});
                break
            }
            cur=y.pos;b=board(&cur.s);
            let ops=menu(&cur.s);
            if ops.is_empty(){return Err("empty continuation".into())}
            let next=if style==0{por12::list(&b,&ops,&path)[0]}else{por9::choices(&b,&ops,style)[0]};
            op=ops[next].clone();
        }
    }
    self.w.menus+=1;
    assert!(self.fronts.len()>start);
    Ok(start..self.fronts.len())
 }
 // Cut the largest unrepresented interval at a public interior coordinate.
 // The queried cylinder is exact. At the work limit the two adjacent gaps
 // retain the quote of their nearest observed representative.
 pub fn law(&mut self,idx:usize)->Res<Vec<Row>>{
    let f=&self.fronts[idx];
    let mut slices=vec![(0.,1.,0usize)];
    let mut out=Vec::<Row>::new();
    let mut trace=vec![];
    for k in 0..4{
        if slices.is_empty(){break}
        let mut at=0;
        for j in 1..slices.len(){
            if slices[j].1-slices[j].0>slices[at].1-slices[at].0{at=j}
        }
        let (a,b,_)=slices.swap_remove(at);
        let r=a+(b-a)*[0.4631,0.5219,0.3967,0.6151][k];
        let mut e=edge(&mut self.w,&f.before,&f.op,Some(r),0.)?;
        let z=&e.law;
        assert!(z.p>0. && z.lo<=r+1e-10&&z.lo+z.p>=r-1e-10);
        let l=z.lo.max(a).min(b);let h=(z.lo+z.p).min(b).max(l);
        if l>a+1e-13{slices.push((a,l,k))}
        if h<b-1e-13{slices.push((h,b,k))}
        let via=e.pos.spent-f.before.spent+if e.pos.s.is_over&&!e.pos.s.player_won{DEATH}else{0.};
        e.pos.spent=0.;
        if self.trace{trace.push(json!([a,b,r,z.lo,z.p,&z.way]))}
        out.push(Row{id:self.states.len(),p:h-l,via,turn:matches!(f.op.run,Action::EndTurn)});
        self.states.push(e.pos);
    }
    let mut rem=0.;
    for (a,b,j) in slices{out[j].p+=b-a;rem+=b-a}
    // An extremely small cylinder can round to zero width in binary64.
    // Only rows with positive weight can participate in a bound (0 * inf).
    out.retain(|r|r.p>0.);
    self.atoms+=out.len();self.residual+=rem;
    if rem<1e-12{self.exact+=1}else{self.approx+=1}
    assert!((out.iter().map(|r|r.p).sum::<f64>()-1.).abs()<1e-9);
    if self.trace{self.laws.push(json!([idx,trace,rem,out.iter().map(|r|r.p).collect::<Vec<_>>()]))}
    Ok(out)
 }
 pub fn sample(&mut self,j:usize,ticket:u64)->Option<u8>{
    let f=&self.fronts[j];
    if f.terminal{return Some(f.hp)}
    let mut p=f.before.clone();let mut op=f.op.clone();let mut history=Vec::new();
    let mut draw=0;
    for _ in 0..128{
        let e=edge(&mut self.w,&p,&op,Some(rank(ticket^draw)),0.).expect("conditional transition");
        self.steps+=1;
        if e.law.choices>0{draw+=1}
        p=e.pos;
        if p.s.is_over{return Some(hp(&p))}
        if matches!(op.run,Action::EndTurn){history.clear()}else{history.push(op.index)}
        let ops=menu(&p.s);
        let i=*por12::list(&board(&p.s),&ops,&history).first()?;
        op=ops[i].clone();
    }
    None
 }
}
