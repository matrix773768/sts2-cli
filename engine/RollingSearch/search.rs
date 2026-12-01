use super::*;
use spire_engine::{entity_input::Frame, environment::Environment, public::Board,
                   rolling_position::{Position, EdgeResult}};
use std::time::Instant;

#[derive(Clone)]
struct ActionRef { key:String, root_native:Option<usize>, source_hand:Option<usize> }
impl ActionRef {
    fn saved(&self)->Self { Self{key:self.key.clone(),root_native:None,source_hand:self.source_hand} }
}
fn key(b:&Board, a:RunAction, hand:&[u64])->String {
    let target=|slot:Option<u32>| slot.map(|i|{
        let e=&b.enemies[i as usize]; (i,e.kind.as_str(),e.max_hp)
    });
    match a {
        PlayCard{hand_idx,target:t}=>format!("card/{}/{:?}/{:?}/{:?}",hand[hand_idx],b.hand[hand_idx],target(t),b.enemies.iter().map(|e|(&e.kind,e.max_hp)).collect::<Vec<_>>()),
        CombatResolveChoice{option}=>format!("choice/{:?}/{option:?}",b.choice),
        DrinkPotion{potion_slot,target:t}=>format!("drink/{potion_slot}/{:?}/{:?}",b.potions,target(t)),
        DiscardPotion{potion_slot}=>format!("discard/{potion_slot}/{:?}",b.potions),
        _=>format!("{a:?}"),
    }
}
// Track only public survivors of a native play. The remaining hand must retain
// its full public order and card facts. All appended cards receive fresh tokens.
fn successor_hand(before:&Board, after:&Board, action:RunAction, ids:&[u64], serial:u64)->Vec<u64>{
    let played=match action{PlayCard{hand_idx,..}=>Some(hand_idx),_=>None};
    let survivors:Vec<_>=before.hand.iter().enumerate().filter(|(i,_)|Some(*i)!=played).collect();
    let transport=matches!(action,PlayCard{..}|DrinkPotion{..}|DiscardPotion{..})
        && after.hand.len()>=survivors.len()
        && survivors.iter().zip(&after.hand).all(|((_,a),b)|*a==b);
    (0..after.hand.len()).map(|i|if transport && i<survivors.len(){ids[survivors[i].0]}
        else{serial+ i as u64}).collect()
}
struct Choices { actions:Vec<(usize,String)>, value:f32 }
impl Choices {
    fn bind(&self, token:&ActionRef,root:bool)->Option<usize>{
        if root {
            if let Some(i)=token.root_native {
                return self.actions.iter().any(|(j,k)|*j==i && *k==token.key).then_some(i)
            }
        }
        let mut found=self.actions.iter().filter(|(_,k)|*k==token.key);
        let first=found.next()?.0;
        found.next().is_none().then_some(first)
    }
}
struct Context<'a,'n> {
    env:&'a Environment, assets:&'a Assets, features:&'a Features, rules:&'a Rules,
    net:&'a Policy<'n>, entry_hp:i32, max_hp:i32, room:&'a str,
}
impl Context<'_,'_> {
    fn evaluate(&self,frame:&Frame,hand:&[u64])->Choices{
        let v=frame.view();
        let mut enc=Encoder::default();
        let raw=enc.encode(v,self.assets);
        let mut filtered=raw.clone();
        filtered.actions.retain(|row|{
            let action=v.menu[row.native_menu_index as usize];
            !(hp(v)==maxhp(v) && blood(v,action) && v.combat.unwrap().powers.is_empty()
                && belt(v)<v.run.belt_capacity as usize
                && !v.combat.unwrap().relics.iter().any(|(s,_)|matches!(s.as_str(),"ReptileTrinket"|"BeltBuckle"))
                && raw.actions.iter().any(|c|{
                    let other=v.menu[c.native_menu_index as usize];
                    !blood(v,other) && !matches!(other,DiscardPotion{..})
                }))
        });
        let local=battle_local::local(&filtered,v,true);
        let mut p=prepare(&local,self.assets,self.features);
        battle_local::forecast(&local,&mut p,v);
        preview::add(&mut p,v);
        let g=self.net.graph(&local,&p,self.rules);
        let pred=self.net.1.borrow_mut().run_phase(&p,&g,false,1.5,false);
        let actions=p.actions.iter().map(|a|{let i=a[2] as usize;(i,key(v.combat.unwrap(),v.menu[i],hand))}).collect();
        Choices{actions,value:pred.values[1]}
    }
}

#[derive(Clone)]
struct Route { moves:Vec<ActionRef>, inherited:bool }
fn permutations(pool:&[ActionRef],prefix:&mut Vec<ActionRef>,limit:usize,old:bool,out:&mut Vec<Route>){
    if !prefix.is_empty(){out.push(Route{moves:prefix.clone(),inherited:old})}
    if prefix.len()==limit{return}
    for (i,action) in pool.iter().enumerate(){
        let rest:Vec<_>=pool.iter().enumerate().filter(|(j,_)|*j!=i).map(|(_,a)|a.clone()).collect();
        prefix.push(action.clone());
        permutations(&rest,prefix,limit,old,out);
        prefix.pop();
    }
}
#[derive(Default)]
pub(super) struct Rolling {
    tail:Vec<ActionRef>, expected:Option<Board>, expected_reward:Option<f32>, exact_support:Vec<(Option<Board>,Option<f32>)>,
    expected_hand:Vec<u64>, expected_value:Option<f32>, pub turns:Vec<Value>,
}
#[derive(Default)]
struct Counts { calls:usize, transfers:usize, unknown:usize, chance:usize, unresolved:usize, binding:usize, terminals:usize, exact:usize, sample:usize, outcomes:usize }
struct Leaf { value:f32, route:Vec<ActionRef>, native:usize, inherited:bool, path:Vec<usize> }
struct First { native:usize, board:Option<Board>, reward:Option<f32>, value:f32, hand:Vec<u64>, support:Vec<(Option<Board>,Option<f32>)> }
struct Search<'a,'n>{
    ctx:Context<'a,'n>, counts:Counts, first:Vec<First>, best:Option<Leaf>, fresh:Option<f32>,
    viable_old:usize, values:Vec<(usize,f32,bool)>, paths:Vec<Vec<usize>>, modes:Vec<&'static str>, serial:u64,
}
impl Search<'_,'_>{
    fn walk(&mut self, pos:&Position, frame:&Frame, menu:&Choices, routes:&[Route],
            prefix:&mut Vec<ActionRef>, first:Option<usize>, hand:&[u64], witness:&mut Vec<usize>){
        let depth=prefix.len();
        // One native edge and one value call per physical prefix; insertion order breaks ties.
        let mut groups:Vec<(usize,Vec<&Route>)>=vec![];
        for route in routes {
            let Some(i)=menu.bind(&route.moves[depth],depth==0) else {self.counts.binding+=1;continue};
            if let Some((_,rs))=groups.iter_mut().find(|(j,_)|*j==i){rs.push(route)}
            else {groups.push((i,vec![route]))}
        }
        for (i,rs) in groups {
            let action=frame.view().menu[i];
            let mut dist=None;
            let next_pos=match pos.child(action){
                EdgeResult::Unknown=>{self.counts.unknown+=1;continue}
                EdgeResult::Chance=>{
                    self.counts.transfers+=1;
                    let opening=depth==0 && self.ctx.env.public_root().is_ok();
                    dist=pos.distribution(action,opening,&mut self.counts.transfers);
                    if dist.is_none(){self.counts.chance+=1;continue}
                    None
                }
                EdgeResult::Unsettled=>{self.counts.transfers+=1;self.counts.unresolved+=1;continue}
                EdgeResult::Next(n)=>{self.counts.transfers+=1;Some(n)}
            };
            let terminal=next_pos.as_ref().and_then(|n|n.board.terminal);
            let next_hand=next_pos.as_ref().map(|n|successor_hand(&pos.board,&n.board,action,hand,self.serial+(depth as u64)*1024)).unwrap_or_default();
            let next=next_pos.as_ref().filter(|n|n.board.terminal.is_none()).map(|n|n.frame(self.ctx.env));
            let choices=next.as_ref().map(|f|{self.counts.calls+=1;self.ctx.evaluate(f,&next_hand)});
            let settle=|b:&Board|->Option<f32>{
                if !matches!(self.ctx.room,"Normal"|"Elite"|"Weak"){return None}
                let won=b.terminal?;
                Some(c_return(won,if won{b.hp}else{0},self.ctx.entry_hp,self.ctx.max_hp,0,0.))
            };
            let mut support=vec![];
            let mode=dist.as_ref().map_or("det",|d|d.0);
            let value=if let Some((mode,outcomes))=dist {
                let mut expected=0.;
                let mut complete=true;
                for (mass,n) in &outcomes {
                    let v=if n.board.terminal.is_some(){
                        let Some(v)=settle(&n.board) else{complete=false;break};v
                    }else{
                        self.counts.calls+=1;
                        let ids=successor_hand(&pos.board,&n.board,action,hand,self.serial+(depth as u64)*1024);
                        self.ctx.evaluate(&n.frame(self.ctx.env),&ids).value
                    };
                    if mode=="exact" && depth==0{
                        support.push(if n.board.terminal.is_none(){(Some(n.board.clone()),None)}else{(None,Some(v))});
                    }
                    expected+=mass*f64::from(v);
                }
                if !complete{self.counts.unresolved+=1;continue}
                if mode=="exact"{self.counts.exact+=1}else{self.counts.sample+=1}
                self.counts.outcomes+=outcomes.len();
                expected as f32
            }else if let Some(c)=&choices{c.value}else{
                let Some(v)=settle(&next_pos.as_ref().unwrap().board) else{self.counts.unresolved+=1;continue};
                self.counts.terminals+=1;v
            };
            assert!(value.is_finite());
            let root=first.unwrap_or(i);
            if depth==0{
                self.first.push(First{native:i,board:next_pos.as_ref().filter(|_|terminal.is_none()).map(|n|n.board.clone()),
                    reward:terminal.map(|_|value),value,hand:next_hand.clone(),support});
            }
            prefix.push(rs[0].moves[depth].saved());
            let old_only=rs.iter().all(|r|r.inherited);
            if rs.iter().any(|r|r.inherited){self.viable_old+=1}
            if !old_only{self.fresh=Some(self.fresh.map_or(value,|x|x.max(value)))}
            witness.push(i);self.paths.push(witness.clone());self.modes.push(mode);
            self.values.push((prefix.len(),value,terminal.is_some()));
            if self.best.as_ref().is_none_or(|b|value>b.value || (value==b.value &&
                (prefix.len(),old_only)<(b.route.len(),b.inherited))) {
                self.best=Some(Leaf{value,route:prefix.clone(),native:root,inherited:old_only,path:witness.clone()});
            }
            if let (Some(f),Some(c))=(&next,&choices){
                if !matches!(action,EndTurn){
                    let longer:Vec<_>=rs.into_iter().filter(|r|r.moves.len()>depth+1).cloned().collect();
                    if !longer.is_empty(){self.walk(next_pos.as_ref().unwrap(),f,c,&longer,prefix,Some(root),&next_hand,witness)}
                }
            }
            witness.pop();prefix.pop();
        }
    }
}
impl Rolling {
    fn decide(&mut self, ctx:Context, frame:&Frame, packed:&Packed, logits:&[f32],value:f32,
                         arm:&str, top:usize, limit:usize, perturb:bool)->usize{
        let tick=Instant::now();
        let board=frame.view().combat.unwrap();
        let mut order:Vec<_>=(0..logits.len()).collect();
        order.sort_by(|&i,&j|logits[j].total_cmp(&logits[i]));
        let greedy=order[0];
        let physical=|j:usize|packed.actions[j][2] as usize;
        let rank_menu:Vec<_>=order.iter().map(|&i|physical(i)).collect();
        if arm=="A"{
            self.turns.push(json!({"greedy":physical(greedy),"picked":physical(greedy),"rank":rank_menu,"root_v":value,"calls":1,"transfers":0}));
            return greedy
        }
        let serial=(self.turns.len() as u64+1)*16384;
        let hand=if self.expected.as_ref()==Some(board) {
            if let Some(v)=self.expected_value.take(){assert!((value-v).abs()<4e-5,"successor encoder mismatch: {value} vs {v}")}
            self.expected_hand.clone()
        }else{(0..board.hand.len()).map(|i|serial+i as u64).collect()};
        let actions=packed.actions.iter().map(|a|{let i=a[2] as usize;(i,key(board,frame.view().menu[i],&hand))}).collect();
        let menu=Choices{actions,value};
        let pool:Vec<_>=order.iter().take(top).map(|&i|ActionRef{key:key(board,frame.view().menu[physical(i)],&hand),root_native:Some(physical(i)),source_hand:match frame.view().menu[physical(i)]{PlayCard{hand_idx,..}=>Some(hand_idx),_=>None}}).collect();
        let mut routes=vec![];
        assert_eq!(arm,"D");
        assert!((3..=4).contains(&limit) && (3..=5).contains(&top));
        permutations(&pool,&mut vec![],limit,false,&mut routes);
        let expected=self.expected.take();
        let arrived=!self.tail.is_empty();
        let matches=expected.as_ref()==Some(board);
        if arrived && matches {
            for n in 1..self.tail.len(){routes.push(Route{moves:self.tail[..n].to_vec(),inherited:true})}
            permutations(&pool,&mut self.tail.clone(),limit,true,&mut routes);
        }
        let old_shifted=self.tail.first().and_then(|t|Some((menu.bind(t,true)?,t.source_hand?)))
            .is_some_and(|(i,slot)|matches!(frame.view().menu[i],PlayCard{hand_idx,..} if slot!=hand_idx));
        let old_first=self.tail.first().map(|a|a.key.clone());
        self.tail.clear();
        let root=Position::root(ctx.env,perturb);
        assert_eq!(&root.board,board);
        let mut s=Search{ctx,counts:Counts::default(),first:vec![],best:None,fresh:None,viable_old:0,values:vec![],paths:vec![],modes:vec![],serial:serial+4096};
        s.walk(&root,frame,&menu,&routes,&mut vec![],None,&hand,&mut vec![]);
        let baseline=s.first.iter().find(|e|e.native==physical(greedy)).map(|e|e.value);
        let covered=baseline.is_some();
        let mut picked=physical(greedy);
        let mut old_win=false;
        let mut depth=0;
        let mut score=None;
        let mut path=vec![];
        let mut native_path=vec![picked];
        if let Some(w)=s.best.filter(|_|covered){
            native_path=w.path;picked=w.native;old_win=w.inherited;depth=w.route.len();score=Some(w.value);
            path=w.route.iter().map(|x|x.key.clone()).collect();
            let edge=s.first.iter().find(|e|e.native==picked).unwrap();
            self.expected_reward=edge.reward;
            self.exact_support=edge.support.clone();
            self.expected=edge.board.clone();
            self.expected_value=self.expected.as_ref().map(|_|edge.value);
            self.expected_hand=edge.hand.clone();
            self.tail=w.route[1..].to_vec();
        }
        let branch_values:Vec<_>=s.first.iter().map(|e|(e.native,e.value)).collect();
        self.turns.push(json!({"greedy":physical(greedy),"picked":picked,"rank":rank_menu,"root_v":value,
            "covered":covered,"comparable":covered && s.first.len()>=2,"changed":picked!=physical(greedy),"depth":depth,
            "old_offered":arrived,"old_match":arrived && matches,"old_legal":s.viable_old>0,"old_only":old_win,"retained_first":old_first.is_some() && old_first.as_ref()==path.first(),
            "fresh_best":s.fresh,"score":score,"actor_child":baseline,"branches":branch_values,"nodes":s.values,
            "selected_native":native_path,"old_hand_shift":old_shifted,"paths":s.paths,"modes":s.modes,"plan":path,"calls":1+s.counts.calls,"transfers":s.counts.transfers,"unknown":s.counts.unknown,
            "chance":s.counts.chance,"unsettled":s.counts.unresolved,"unbound_routes":s.counts.binding,
            "terminal_nodes":s.counts.terminals,"exact_edges":s.counts.exact,"sample_edges":s.counts.sample,"outcomes":s.counts.outcomes,"search_ns":tick.elapsed().as_nanos() as u64}));
        packed.actions.iter().position(|a|a[2] as usize==picked).unwrap()
    }
    pub(super) fn check_real(&mut self,after:View,ended:bool,reward:f32){
        if !self.exact_support.is_empty(){
            assert!(self.exact_support.iter().any(|(b,r)|if ended{
                r.is_some_and(|v|(v-reward).abs()<1e-6)
            }else{b.as_ref()==after.combat}),"actual event missing from exact public support");
            self.exact_support.clear();
        }
        if let Some(r)=self.expected_reward.take(){assert!(ended && (r-reward).abs()<1e-6,"terminal return mismatch")}
        if let Some(b)=&self.expected{assert_eq!(Some(b),after.combat,"predicted public successor mismatch")}
    }
}
pub(super) fn choose(rolling:&mut Rolling,d:&Driver,frame:&Frame,p:&Packed,logits:&[f32],value:f32,
                     a:&Assets,f:&Features,r:&Rules,net:&Policy,entry:i32,max:i32,job:&Value)->usize{
    let ctx=Context{env:d.environment(),assets:a,features:f,rules:r,net,entry_hp:entry,max_hp:max,
        room:d.environment().encounter().unwrap().1};
    // An optional wider/deeper read-only probe is made only at a specified
    // decision. The collector exits there, before applying its proposed action.
    let probing=job["probe_step"].as_u64()==Some(rolling.turns.len() as u64);
    let top=if probing{job["probe_top"].as_u64().unwrap_or(3)}else{3};
    let limit=if probing{job["probe_depth"].as_u64().unwrap_or(3)}else{3};
    rolling.decide(ctx,frame,p,logits,value,job["arm"].as_str().unwrap(),top as usize,limit as usize,job["perturb"]==true)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rebind_requires_current_identity() {
        let menu=Choices{actions:vec![(1,"first copy".into()),(0,"second copy".into())],value:0.};
        let fresh=ActionRef{key:"first copy".into(),root_native:Some(0),source_hand:None};
        assert_eq!(menu.bind(&fresh,true),None);
        assert_eq!(menu.bind(&fresh.saved(),true),Some(1));
        let missing=Choices{actions:vec![(0,"second copy".into())],value:0.};
        assert_eq!(missing.bind(&fresh.saved(),false),None);
        let ambiguous=Choices{actions:vec![(2,"x".into()),(3,"x".into())],value:0.};
        assert_eq!(ambiguous.bind(&ActionRef{key:"x".into(),root_native:None,source_hand:None},true),None);
    }
}
