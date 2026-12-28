// A restricted proposer, inspired by POR's physical hand masks. No
// estimate in this module certifies a legal path, a win or a dominance.
// The chosen plans are materialized by play() on each new public state.
const OPEN8:usize=12;
#[derive(Copy,Clone,Default)]
struct PorItem {
    act:u8, copies:u8, stop:bool, energy:i32, order:i32, gain:i32,
    hits:[i32;5], guard:i32, setup:i32, penalty:i32, qty:i32,
    expose:u8, rebate:i32, consume:bool, created:i32, boost:i32,
}
#[derive(Default,Clone,Copy)]
struct PorSum {
    hits:[i32;5],guard:i32,gain:i32,setup:i32,penalty:i32,energy:i32,qty:i32,stops:u8, free:i32,vul:u8,boost:i32
}
#[derive(Default)]
struct PorStats {
    plans:u64,atoms:u64,subsets:u64,legal:u64,edges:u64,fallback:u64,
    exact:u64,invalid:u64,forced:u64,alts:u64
}
struct PorScene {
    hp:[i32;5], attack:[i32;5], n:usize, gap:i32, energy:i32, life:i32, enemy:u8, phase:u8
}
impl PorScene {
    fn read(g:&Game,s:&State)->Self{
        let mut a=Self{hp:[0;5],attack:[0;5],n:0,energy:i32::from(s.x[18]),gap:0,enemy:g.enemy,phase:s.x[12],
             life:if s.x[121]>0{i32::from(s.x[120])}else{1000}};
        for (j,&k)in HP.iter().enumerate(){
            if s.x[k]>0{
                a.hp[j]=i32::from(s.x[k])+block_at(s,j)+if j==0{i32::from(s.x[374])}else{0};
                a.attack[j]=enemy_now(g,s,j);
                a.gap+=a.attack[j];
                a.n=j+1
            }
        }
        a.gap=(a.gap-shield_now(s)-i32::from(s.x[168])-i32::from(s.x[46])).max(0);
        a
    }
    fn estimate(&self,r:PorSum)->[i32;4]{
        let mut dead=true;
        let mut dmg=0;let mut pressure=r.guard;let mut kills=0;
        for j in 0..self.n{
            if self.hp[j]==0{continue}
            let hit=r.hits[j];let left=self.hp[j]-hit;
            dmg+=hit.min(self.hp[j]);
            if left<=0{
                pressure+=self.attack[j];kills+=1;
            }else{
                dead=false;
                if hit>0 && ((self.enemy==123 && self.phase<=1 && left<=75 && self.hp[j]>75)
                    ||(self.enemy==201 && self.phase==1 && left<=160)) {pressure+=self.attack[j];}
            }
        }
        let saved=pressure.min(self.gap);
        let survival=if self.life<=self.gap && self.life>self.gap-saved{600}else{0};
        let kill=if dead && self.enemy!=128 && self.enemy!=206 {4000} else {0};
        let control=kills*50+survival+kill;
        let bonus=r.gain*16+r.qty*2+r.setup+control-r.penalty;
        [dmg*6+saved*13+bonus, dmg*12+saved*8+bonus, dmg*4+saved*21+bonus,dmg*5+saved*11+bonus+r.setup+r.gain*16]
    }
}
impl PorSum{
    #[inline]
    fn with(mut self,x:PorItem)->Self{
        for j in 0..5{
            if x.hits[j]>0{
                let raw=x.hits[j]+self.boost;
                self.hits[j]+=raw+if self.vul&(1<<j)!=0{raw/2}else{0}
            }
        }
        self.vul|=x.expose;
        self.boost+=x.boost;
        if self.free>0 && x.consume{self.energy-=x.rebate;self.free-=1;}
        self.free+=x.created;
        self.guard+=x.guard;self.setup+=x.setup;self.gain+=x.gain;self.energy+=x.energy;
        self.qty+=x.qty;self.penalty+=x.penalty;self.stops+=u8::from(x.stop);
        self
    }
}
#[derive(Clone,Copy,Default)]
struct PorBest{top:[(i32,u16);4],runner:(i32,u16)}
impl PorBest{
    fn add(&mut self,r:[i32;4],m:u16){
        if r[0]>self.top[0].0{self.runner=self.top[0];}
        else if r[0]>self.runner.0{self.runner=(r[0],m)}
        for (q,n) in self.top.iter_mut().zip(r){if n>q.0{*q=(n,m)}}
    }
}
#[inline]
fn stop_at(m:&Move)->bool{
    m.turn||m.draw>0||m.state.x[FORK]>0||m.state.x[CHOICE]>0||m.state.won()||forced_only(&m.state)
}
fn short_front(m:Move,a:u8)->Front{
    Front{m,spent:u32::from(m.cost),path:u128::from(a),len:1,turns:m.turn as u8,carry:()}
}
fn por_slots(a:u8,s:&State)->Option<(usize,bool)>{
    match a{
        1..=64=>Some(((a as usize-1)/4,false)),
        102..=117=>Some((a as usize-102,false)),
        88..=90|93|120=>Some((usize::from(s.x[38])-1,true)),
        _=>None
    }
}
fn por_approx(g:&Game,s:&State,m:&Move,scene:&PorScene,a:u8)->PorItem{
    let z=&m.state;
    let mut item=PorItem{act:a,copies:1,stop:stop_at(m),
            penalty:i32::from(m.cost)*14,energy:scene.energy-i32::from(z.x[18]),
            guard:shield_now(z)-shield_now(s),..PorItem::default()};
    let mut setup=0;let mut weak=0;
    for j in 0..scene.n {
        let k=HP[j];if s.x[k]==0{continue}
        let hp=i32::from(z.x[k])+block_at(z,j)+if j==0{i32::from(z.x[374])}else{0};
        item.hits[j]=(scene.hp[j]-hp).max(0);
        if z.x[k]==0{continue}
        let v=z.x[VUL[j]].saturating_sub(s.x[VUL[j]]);
        let w=z.x[WEAK[j]].saturating_sub(s.x[WEAK[j]]);
        setup+=i32::from(v.min(2))*13+i32::from(w.min(2))*12;
        if w>0{weak+=(scene.attack[j]+2)/4}
        if v>0{item.order+=540;if s.x[VUL[j]]==0{item.expose|=1<<j;}}
    }
    item.guard+=weak;
    let ability=(i32::from(z.x[17])-i32::from(s.x[17])).clamp(-3,5)
            +i32::from(z.x[32].saturating_sub(s.x[32]).min(4));
    item.setup=setup+ability*22;
    if ability>0{item.order+=640}
    if item.energy<0{item.order+=750}
    if let Some((k,free))=por_slots(a,s){
        let c=g.cards[k];
        let n=if free{1}else{count(s.h,k)-u8::from(s.x[38]==k as u8+1)};
        item.copies=n;
        item.qty=1;
        // Pay one shared charge just once, even if every individual
        // trial can spend the same free attack. Real play still decides legality.
        if c.hit>0{
            let mut y=*s;y.x[71]=0;
            let usual=i32::from(price_at(g,&y,k,free));
            item.consume=true;
            item.created=i32::from(z.x[71])-i32::from(s.x[71].saturating_sub(1));
            item.energy+=usual-i32::from(price_at(g,s,k,free));
            item.rebate=usual;
            if c.kind==47{item.order+=430;}
            if s.x[71]>0{item.order+=usual*26;}
        }
        item.boost=ability.clamp(0,4);
        if por_power(g,s,k){
            item.setup+=match c.kind{
                8=>5,49|88|89|100|102|125=>65,_=>36
            };
            item.order+=600;
        }
        if c.kind==67{item.order-=80}
        if c.kind==41{item.setup+=24;item.order+=500}
        if c.kind==28{item.order+=750;item.setup+=25}
        if c.kind==214 && s.x[383]>1{item.setup+=24;item.order+=220}
        if c.kind==219 || c.kind==34{item.guard+=i32::from(z.x[46].saturating_sub(s.x[46]))}
        if c.kind==217{item.guard=scene.gap-(telegraph(g,z).0 as i32-shield_now(z)).max(0)}
        if c.kind==218{item.penalty+=30}
        if c.hit>0{item.order+=i32::from(c.hit)}
        if free{item.order+=150}
    }else{
        item.penalty+=20;
        item.order+=if item.energy<=0{95}else{0};
        if a==82 || a==87{
            if generation_mass(m).is_some(){item.setup+=55}
            if z.x[CHOICE]>0{item.setup+=22}
        }
    }
    if item.stop && !m.state.won(){
        if z.x[FORK]!=0{
            item.gain=2;
            if let Some((k,_))=por_slots(a,s){
                let card=g.cards[k];
                if card.kind==43{item.setup+=i32::from(card.hit)*(3+i32::from(card.up))*5}
            }
        }else{item.gain=i32::from(m.draw).min(3)}
        if z.x[CHOICE]!=0{item.setup+=15}
        item.order-=3000;
        if z.x[CHOICE]!=0 && m.draw==0{item.order+=1000}
    }
    item
}
// Estimate all feasible submultisets of at most ten cards and two items.
// The multiplicity loop quotients masks differing only on identical cards.
fn por_walk(scene:&PorScene,items:&[PorItem],idx:usize,mask:u16,state:PorSum,best:&mut PorBest,z:&mut PorStats){
    for k in idx..items.len(){
        let c=items[k];
        if c.copies==0{continue}
        let mut q=state;let mut m=mask;
        for _ in 0..c.copies {
            q=q.with(c);
            if q.stops>1 || q.energy>scene.energy {break}
            // Physical copies occupy consecutive bits in the subset mask.
            m|=1<<(k+((m>>k).trailing_ones() as usize));
            best.add(scene.estimate(q),m);z.subsets+=1;
            por_walk(scene,items,k+usize::from(c.copies),m,q,best,z);
        }
    }
}

// A prior card can lock skills, invalidate a target, or reduce energy.
// Recheck on the real state before each step. Skip a stale card or
// retarget it, and never pass through an unresolved public choice.
fn por_emit(g:&Game,mut s:State,mask:u16,items:&[PorItem],z:&mut PorStats)->Option<Front>{
    let mut path=0u128;let mut len=0;let mut paid=0u32;
    let mut second=false;
    for j in 0..=items.len(){
        let mut a=if j==items.len(){0}else if mask&(1u16<<j)==0{continue}else{items[j].act};
        if second{a=match a{87=>82,94..=96=>a-10,97=>92,119=>118,_=>a}}
        let mut b=[0;96];
        let q=legal(g,s,&mut b);z.legal+=1;
        if !b[..q].contains(&a) {
            // Only retarget a still-available copy of the same card.
            if matches!(a,88..=90|93|120) && s.x[38]==0{return None}
            let re=por_slots(a,&s);
            let Some((k,free))=re else{return None};
            if let Some(&v)=b[..q].iter().find(|&&c|por_slots(c,&s)==Some((k,free))){a=v}
            else{z.invalid+=1;continue}
        }
        if a==82 || matches!(a,84..=86|92|118){second=true;}
        let m=play(g,s,a);z.edges+=1;
        path|=(a as u128)<<(8*len);len+=1;paid+=u32::from(m.cost);s=m.state;
        if stop_at(&m)||a==0{return Some(Front{m,path,len,spent:paid,turns:m.turn as u8,carry:()})}
    }
    None
}
fn por_plan(p:&mut Propose,s:State,width:usize,z:&mut PorStats)->Option<Vec<Front>>{
    z.plans+=1;
    let lookup=generation_view(p.game,&s).ok()?;
    let g=lookup.as_ref().unwrap_or(p.game);
    if s.x[CHOICE]!=0{
        // Card selections are uncommon, and can themselves change prices,
        // targets or hand composition. Keep the exact proposer on this path.
        z.fallback+=1;
        return inventory(p,s,width.saturating_sub(1),180)
    }
    let mut b=[0;96];
    let n=legal(g,s,&mut b);z.legal+=1;
    if n==0{return None}
    if n==1||forced_only(&s){
        z.edges+=1;z.forced+=1;
        return Some(vec![short_front(play(g,s,b[0]),b[0])])
    }
    let scene=PorScene::read(g,&s);let mut pick=[PorItem::default();19];
    let mut value=[i32::MIN;19];
    let mut focal=[[PorItem::default();16];5];
    let mut win=None;
    let hot_ok=simple2(g,&s);
    for &a in &b[..n]{
        if discard(a)||a==0{continue}
        z.atoms+=1;z.edges+=1;
        let m=if active(g,&s,hot_ok,a){hot(g,s,a)}else{play(g,s,a)};
        if m.state.won() && !loss(&m.state){
            let f=short_front(m,a);
            if m.cost==0{z.exact+=1;return Some(vec![f])}
            if win.is_none_or(|w:Front|w.spent>f.spent){win=Some(f)}
        }
        let q=por_approx(g,&s,&m,&scene,a);
        let ix=match por_slots(a,&s){
            Some((k,false))=>k,Some((_,true))=>16,
            _ if matches!(a,87|94..=97|119)=>18,_=>17,
        };
        let mut score=scene.estimate(PorSum{free:i32::from(s.x[71]),..PorSum::default()}.with(q))[0];
        if let Some((_,_))=por_slots(a,&s){
            for j in 0..scene.n{
                if q.hits[j]>0{score+=60-scene.hp[j].min(55);}
            }
        }
        if ix<16 && g.cards[ix].target==1{let j=if a>64{4}else{usize::from(a-1)%4};focal[j][ix]=q;}
        if score>value[ix]{value[ix]=score;pick[ix]=q}
    }
    let mut ans=Vec::with_capacity(width);
    if let Some(v)=win{ans.push(v)}
    // Keep the permutation explicit. Energy refunds before spend, bonuses
    // before damage, then a single interruptible or random action at the end.
    let mut items=[PorItem::default();OPEN8];let mut n=0;
    for a in pick{
        if a.copies==0{continue}
        if n+usize::from(a.copies)>OPEN8{return None}
        let mut j=n;
        for _ in 0..a.copies{
            items[n]=PorItem{copies:0,..a};n+=1;
        }
        items[j]=a;
        while j>0 && (items[j-1].order<a.order){
            let mut start=j-1;
            while start>0 && items[start].copies==0{start-=1}
            items[start..j+usize::from(a.copies)].rotate_left(j-start);
            j=start;
        }
    }
    assert!(items[..n].windows(2).all(|x|x[0].order>=x[1].order));
    let mut hands=[[PorItem::default();OPEN8];6];
    let mut ranks=[PorBest::default();6];
    hands[0]=items;
    let mut total=1;
    for target in 0..scene.n{
        if scene.n<2 || scene.hp[target]==0{continue}
        let mut a=items;let mut dirty=false;
        for x in &mut a[..n]{
            if let Some((k,false))=por_slots(x.act,&s){
                let q=focal[target][k];
                if q.act!=0 && q.act!=x.act{
                    *x=PorItem{copies:x.copies,..q};
                    dirty=true;
                }
            }
        }
        if dirty{hands[total]=a;total+=1}
    }
    let mut opt=[(0,0,0);4];
    let mut lead=0;
    for i in 0..total{
        por_walk(&scene,&hands[i][..n],0,0,PorSum{free:i32::from(s.x[71]),..PorSum::default()},&mut ranks[i],z);
        for (m,(v,b)) in ranks[i].top.iter().copied().enumerate(){
            if v>opt[m].0{opt[m]=(v,i,b)}
        }
        if ranks[i].top[0].0>ranks[lead].top[0].0{lead=i}
    }
    let mut other=(0,lead,ranks[lead].runner.1);
    for (i,r) in ranks[..total].iter().enumerate(){
        if i!=lead && r.top[0].0>other.0{other=(r.top[0].0,i,r.top[0].1)}
    }
    let mut ids=[0;9];
    for (ix,(_,index,mask)) in [opt[0],opt[1],opt[2],other,opt[3],(1,lead,ranks[lead].runner.1),
           (1,0,ranks[0].top[0].1),(1,0,ranks[0].runner.1),(1,0,0)].into_iter().enumerate(){
        if ans.len()>=width{break}
        if mask==0 && ix<8{continue}
        let id=index*65536+usize::from(mask);
        if ids[..ix].contains(&id)&&mask!=0{continue}
        ids[ix]=id;
        if let Some(f)=por_emit(g,s,mask,&hands[index][..n],z){
            if f.m.state.won()&&f.spent==0 && !loss(&f.m.state){z.exact+=1;return Some(vec![f])}
            if !ans.iter().any(|&h|!different(f,h)){ans.push(f)}
        }else{z.invalid+=1}
    }
    if ans.is_empty(){z.fallback+=1;return inventory(p,s,width.saturating_sub(1),180)}
    if ans.len()>1{z.alts+=1}
    Some(ans)
}
fn por_bench(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let alg:usize=num(x);
    let times:usize=num(x);
    let check:usize=num(x);
    let n:usize=num(x);
    let inputs=(0..n).map(|_|read_state(x)).collect::<Vec<_>>();
    let mut q=setup(g,initial,net,false);
    let mut z=PorStats::default();
    let mut quotes=0;let mut instant=0;let mut sum=0;
    let mut before=0;let mut logic=0;
    for i in 0..times{
        for (j,&s)in inputs.iter().enumerate(){
            let a=Instant::now();
            let v=match alg{
                0=>inventory(&mut q.p,s,0,180),
                10=>inventory(&mut q.p,s,2,180),
                11=>inventory(&mut q.p,s,11,180),
                12=>inventory(&mut q.p,s,11,1000),
                1..=6=>por_plan(&mut q.p,s,alg,&mut z),
                _=>panic!("profile")
            }.expect("nonempty");
            before+=a.elapsed().as_nanos();
            let at=Instant::now();
            let vals=v.iter().map(|&f|q.price(f)).collect::<Vec<_>>();
            quotes+=vals.len();
            let k=(0..v.len()).min_by_key(|&p|vals[p]).unwrap();
            if v[k].m.state.won()&&!loss(&v[k].m.state){instant+=1;}
            sum+=vals[k];logic+=at.elapsed().as_nanos();
            if i==0 && check>0{
                for (h,&f)in v.iter().enumerate(){
                    verify_word(g,s,f);
                    println!("F {j} {h} {} {} {} {} {} {} {} {} {} {}",k,f.path,f.len,f.spent,
                        f.m.draw,f.m.turn as u8,f.m.state.won() as u8,vals[h],code10(f.m.state),f.m.state.x[FORK]);
                }
            }
        }
    }
    let w=q.p.w;
    println!("J {alg} {} {quotes} {sum} {instant} {before} {logic} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        n*times,q.stats.net_ns,q.stats.net_calls,w.nodes,w.edges,z.plans,z.atoms,z.subsets,z.legal,z.edges,z.fallback,z.exact,z.invalid,z.forced,z.alts)
}
