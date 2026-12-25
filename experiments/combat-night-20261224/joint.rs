
// A joint sketch for up to four live enemies. Creature identity in the output keys
// is resolved against the initial Driver, never a compacted target number.
// This lossy sketch affects proposal order only. Native reactions always win.
#[derive(Clone,Copy,PartialEq,Eq,Debug,Default,serde::Serialize)]
struct Opponent{life:i32,v:i32,w:i32,a:i32}
#[derive(Clone,Copy,Default)]
struct Bundle{path:Prefix,targets:u32,foes:[Opponent;4]}
impl BoardModel<'_>{
    fn joint(&self,o:Options,m:&mut Meter,v:View)->Vec<Nominee>{
        let b=v.combat.unwrap();let n=b.enemies.len();
        let mut first=Bundle{path:Prefix{first:NA,r:self.init,..Default::default()},..Default::default()};
        let mut threat=[0i32;4];
        for (j,e)in b.enemies.iter().enumerate(){
            if e.hp<=0{continue}
            first.foes[j]=Opponent{life:e.hp+e.block,v:stacks(&e.powers,"Vulnerable"),w:stacks(&e.powers,"Weak"),a:stacks(&e.powers,"Artifact")};
            threat[j]=e.attack.map_or(0,|(x,k)|x.max(0)*k as i32);
        }
        let total:i32=threat.iter().sum();
        let mut targeted=[false;15];let mut known=[false;15];
        for (j,a)in v.menu.iter().enumerate(){
            if Some(j)==v.masked{continue}
            match *a{
                PlayCard{hand_idx:i,target} if i<10=>{known[i]=true;targeted[i]=target.is_some()}
                DrinkPotion{potion_slot:i,target} if i<5=>{known[10+i]=true;targeted[10+i]=target.is_some()}
                _=>{}
            }
        }
        // If a currently unaffordable attack later becomes payable, its real menu
        // must still validate the proposed hand slot and target.
        for x in &self.abilities{
            if !known[x.order as usize]{
                targeted[x.order as usize]=(x.attack && !matches!(x.name,"Cleave"|"Thunderclap"|"Stomp"|"SwordBoomerang"))||x.name=="Tremble";
            }
        }
        let label=|z:Bundle,reveal:bool|->Nominee{
            let r=z.path.r;let mut incoming=0;let mut live=0;let mut bonus=0;
            for i in 0..n{
                if z.foes[i].life<=0{continue}
                incoming+=if z.foes[i].w>0&&first.foes[i].w==0{threat[i]*3/4}else{threat[i]};
                live+=1;bonus+=10*z.foes[i].v.clamp(0,2)
            }
            let shield=if self.ori&&r.block==0{6}else{r.block};
            let saved=total-(incoming-shield).max(0)-(self.init.hp-r.hp);
            let paid=(r.mask>>10).count_ones() as i32;
            let score=if live==0{
                100000+(r.hp-self.init.hp)*200-paid*1000-z.path.depth as i32*4
            }else{
                14*r.damage+55*saved-395*paid+bonus+95*(n as i32-live)+
                    39*(r.strength-self.init.strength)+16*r.e+if reveal{85+25*r.e}else{0}
            };
            Nominee{node:z.path,targets:z.targets,lines:z.foes,score,kill:live==0,barrier:reveal,saved,paid}
        };
        let mut pool=Vec::with_capacity(o.work.min(384)+1);pool.push(first);
        let mut endings=Vec::with_capacity(o.work.min(384)+1);endings.push(label(first,false));
        let largest=self.abilities.iter().map(|x|x.order).max().unwrap_or(0);
        let mut heads=vec![0usize;1usize<<(largest+1)];
        let mut h=0;
        'stop:while h<pool.len(){
            let z=pool[h];h+=1;
            for &x in &self.abilities{
                let slot=x.order as usize;
                if z.path.r.mask&(1<<slot)!=0 || x.pot&&z.path.r.mask>>10!=0 {continue}
                let aoe=matches!(x.name,"Stomp"|"Cleave"|"Thunderclap");
                let random=x.name=="SwordBoomerang" && z.foes.iter().filter(|y|y.life>0).count()>1;
                let target=targeted[slot];
                for j in 0..if target{n}else{1}{
                    if target&&z.foes[j].life<=0{continue}
                    let mut r=z.path.r;
                    let mut next=z.foes;
                    let mut reveal=false;
                    let mut damage=0;
                    let mut acted=false;
                    for k in 0..n{
                        let e=z.foes[k];
                        if e.life<=0 || target&&k!=j || !target&&!aoe&&acted{continue}
                        let local=Resources{damage:0,vul:e.v,weak:e.w,artifact:e.a,..z.path.r};
                        let Some((s,boundary))=self.apply(local,x)else{break};
                        if !acted{r=s;acted=true}
                        reveal|=boundary||random;
                        // Random assignment is an opportunity, never an asserted kill.
                        if !random{
                            damage+=s.damage.min(e.life);
                            next[k]=Opponent{life:(e.life-s.damage).max(0),v:s.vul,w:s.weak,a:s.artifact};
                        }
                    }
                    if !acted{continue}
                    r.damage=z.path.r.damage+damage;
                    (r.vul,r.weak,r.artifact)=(next[0].v,next[0].w,next[0].a);
                    m.steps+=1;
                    let targets=z.targets|((j as u32)<<(2*z.path.depth));
                    let mut child=Bundle{path:z.path.extend(x.order,r),foes:next,targets};
                    let q=label(child,reveal);endings.push(q);
                    if m.steps>=o.work{m.truncated=1;break 'stop}
                    if q.kill||reveal{continue}
                    let mut k=heads[r.mask as usize];let mut duplicate=false;
                    while k>0{
                        let a=pool[k];
                        if a.path.r==r&&a.foes==next&&a.path.first==child.path.first&&(a.targets&3)==(targets&3){duplicate=true;break}
                        k=a.path.prev;
                    }
                    if duplicate{m.same+=1;continue}
                    child.path.prev=heads[r.mask as usize];heads[r.mask as usize]=pool.len();
                    pool.push(child);
                }
            }
        }
        m.visited=h;m.states=pool.len();m.unsupported=self.unsupported;m.endings=endings.len();
        m.reveals=endings.iter().filter(|x|x.barrier).count();
        m.kills=endings.iter().filter(|x|x.kill).count();
        let mut ids:Vec<usize>=(0..endings.len()).collect();
        ids.sort_unstable_by_key(|&i|(std::cmp::Reverse(endings[i].score),i));
        let mut used=0u64;
        let mut order=vec![];
        let mut add=|i|{if !order.contains(&i)&&order.len()<o.k{order.push(i)}};
        add(ids[0]);
        for &i in ids.iter().filter(|&&i|endings[i].kill).take(o.k/3){add(i)}
        for paid in 0..=1{
            for bound in [0,total/2,total]{
                if let Some((i,_))=endings.iter().enumerate().filter(|(_,x)|x.paid==paid && !x.barrier &&
                            (x.kill||x.saved>=bound)).max_by_key(|(j,x)|(x.node.r.damage,x.score,std::cmp::Reverse(*j))){add(i)}
            }
        }
        if let Some(&i)=ids.iter().find(|&&j|endings[j].barrier){add(i)}
        add(0);
        for &i in &ids{
            let x=endings[i];
            if x.node.first!=NA{
                let bit=1u64<<(x.node.first+16*(x.targets&3)as u8);
                if used&bit==0{add(i);used|=bit}
            }
        }
        for &i in ids.iter().take(o.k){add(i)}
        m.sent=order.len();
        order.into_iter().map(|i|endings[i]).collect()
    }
}
