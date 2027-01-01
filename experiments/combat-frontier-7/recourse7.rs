// A decision only after the public hand is received. The inner conditional
// worlds have their own seeds. Their scores never enter the outer price.
// The winner gets ONE action on the unexamined outer trajectory.
struct Reopen7 {
    mode:usize,attempts:usize,probes:usize,visits:usize,changes:usize,inner:usize,
    audit:Vec<Value>,turn:u32,
}
impl Reopen7 {
    fn new(mode:usize)->Self{
        Self{mode,attempts:0,probes:0,visits:0,changes:0,inner:0,audit:vec![],turn:0}
    }
    fn root_pick(&mut self,d:&mut Driver,v:View,i:usize,job:Run7)->usize{
        let usual=por::rank(v,6,&[]);
        let first=usual[0];let b=v.combat.unwrap();
        let width=self.mode/10%10;
        let rounds=match self.mode%10{0=>2,1=>4,2=>8,3=>1,_=>panic!("unknown resolution dose")};
        let max=if self.mode>=200{2}else{1};
        if self.attempts>=max || self.turn==b.turn || usual.len()<2{return first}
        self.turn=b.turn;self.visits+=1;
        let frame=d.observe();
        let q=frame.view();let board=q.combat.unwrap();
        assert!(q.menu==v.menu&&q.masked==v.masked);
        let mut offer=vec![first];
        let propose=|offer:&mut Vec<usize>,a:usize|{
            if !offer.contains(&a) && !matches!(q.menu[a],DiscardPotion{..}){
                offer.push(a);
            }
        };
        for style in [14,22]{
            propose(&mut offer,por::rank7(q,&[],&por::Budget7::new(board,style))[0]);
        }
        if width>=1 && offer.len()<2 {propose(&mut offer,usual[1]);}
        if width>=2 {
            for &h in usual.iter().take(4){
                if offer.len()>=3{break}
                propose(&mut offer,h);
            }
        }
        if offer.len()<2{return first}
        self.attempts+=1;
        let carry=SEVEN_BOUND.with_borrow_mut(std::mem::take);
        let mut evidence=vec![vec![];offer.len()];
        let mut valid=true;
        // One disjoint stream family for the inner decision. Stable on the same
        // public turn, shared across candidates and unrelated to outer randomness.
        for k in 0..rounds{
            let seed=4_012_134_050_060_000+u64::from(board.turn)*1_000_003+k*79_001;
            let mut copy=Driver::from_environment(d.environment().paired_world(seed));
            let f=copy.observe();let u=f.view();
            assert!(u.combat==q.combat && u.menu==q.menu && u.masked==q.masked);
            for (slot,&action)in offer.iter().enumerate(){
                let opts=Run7{depth:0,cap:224,policy:0,full:job.full,detail:0};
                let r=outcomes7(copy.clone(),f.clone(),&[action],opts);
                self.probes+=1;
                self.inner+=r["n"].as_u64().unwrap()as usize;
                if let Some(h)=r["hp"].as_i64(){evidence[slot].push(h)}
                else{
                    assert_eq!(r["error"],"cap");
                    valid=false;break
                }
            }
            if !valid{break}
        }
        SEVEN_BOUND.with_borrow_mut(|x|*x=carry);
        let mut chosen=0;
        if valid{
            let mut value=evidence[0].iter().sum::<i64>()+rounds as i64;
            for (j,row)in evidence.iter().enumerate().skip(1){
                let total=row.iter().sum::<i64>();
                if total>value{chosen=j;value=total;}
            }
        }
        self.changes+=usize::from(chosen!=0);
        if job.detail>0{self.audit.push(json!([i,board.turn,&offer,evidence,chosen,valid]));}
        offer[chosen]
    }
}
