// Stored in the same Search2 arena. Bytes 152..160 hold a unique handle;
// no proxy flags or card statistics are used for transition equivalence.
use crate::wide12::Store;
fn handle12(pool:&Store,id:usize)->State{
    let p=&pool.states[id];
    let mut s=State::default();
    s.x[152..160].copy_from_slice(&(id as u64).to_le_bytes());
    s.b=(p.s.player.draw.len().min(255))as u128;
    s.r=(p.s.player.discard.len().min(255))as u128;
    s.x[0]=u8::from(!p.s.is_over);
    s.x[120]=crate::wide12::hp(p);
    s.x[121]=p.s.player.max_hp.clamp(1,255)as u8;
    if !p.s.is_over{
        let b=crate::board(&p.s);
        s.x[32]=crate::por9::incoming(&b).clamp(0,255)as u8;
        s.x[18]=b.energy.clamp(0,255)as u8;
    }
    assert_eq!(s.won(),p.s.is_over);
    s
}
impl Search2<'_>{
    fn danger12(&self,s:&State)->u16{
        if self.pool12.is_some(){s.x[32]as u16}else{telegraph(self.data.p.game,s).0}
    }
    fn list12(&mut self,id:usize,root:bool)->Option<usize>{
        let pool=self.pool12.as_mut().unwrap();
        let s=self.states[id].s;
        let start=pool.w.fuel;
        let id12=u64::from_le_bytes(s.x[152..160].try_into().unwrap())as usize;
        let grades=pool.prices(id12,root).expect("root and child menus").map(|i|{
            let a=&pool.fronts[i];
            let mut z=s;
            if a.terminal{z.x[0]=0;z.x[120]=a.hp}
            let step=matches!(a.op.run,crate::Action::EndTurn);
            let spent=if a.terminal{a.base}else{a.before.spent};
            let m=Move{state:z,draw:u8::from(a.random),turn:step,after:0,intents:0,cost:0,incoming:0};
            let f=Front{carry:(),m,spent:spent as u32,path:i as u128,len:a.seq.len()as u8,turns:step as u8};
            Rate{f,b:1000.*a.base}
        }).collect::<Vec<_>>();
        self.z.fuel+=800+(pool.w.fuel-start)*225;
        self.z.menus+=1;self.z.leaves+=grades.len();
        let j=self.menus.len();
        self.menus.push(grades);self.states[id].rated=j;
        Some(j)
    }
    fn rows12(&mut self,f:Front)->Option<Vec<Outcome>>{
        let pool=self.pool12.as_mut().unwrap();
        let law=pool.law(f.path as usize).expect("public probability rows");
        self.z.raw+=law.len();
        self.z.fuel+=350+law.len()as u64*930;
        let mut out=vec![];
        for row in law{
            let s=handle12(self.pool12.as_ref().unwrap(),row.id);
            let id=self.intern(s);
            self.states[id].route=if s.won(){4}else{3};
            let t=Trace2{via:row.via*1000.,turn:if row.turn{1.}else{0.},..Trace2::default()};
            out.push(Outcome{id,p:row.p,t});
        }
        Some(out)
    }
}
pub(crate) fn quote12(p:crate::kernel9::Position,inspect:bool,trace:bool,closed:bool,index:u64,depth:usize,fuel:u64)
        ->crate::Res<(Vec<usize>,crate::V)>{
    let pool=Store::new(p,inspect,trace,closed);
    let s=handle12(&pool,0);
    let g=Game::default();
    // The compact G1 evaluator is only defined on encoded feature tables.
    // Extended fragments use the NNUE-5 public endpoint interface.
    let head=Head::load(&std::env::var("COMPACT_G1").unwrap(),b'P');
    let ctx=head.context(&[0.;357]);
    let net=Net{head,ctx,check:false,prune:true,legacy:None};
    let cfg=Config2{mode:40,por:3,leaf:0,depth,groups:4,fuel:fuel*1000,extra:0,safety:60000,flags:0};
    let mut q=Search2::blank(&g,s,&net,cfg);
    q.pool12=Some(pool);
    q.install12(s);
    q.solve12(index);
    let r=&q.nodes[0];let pool=q.pool12.as_ref().unwrap();
    let j=r.win;let f=&pool.fronts[r.acts[j].f.path as usize];
    let entries=r.acts.iter().map(|a|{
        let x=&pool.fronts[a.f.path as usize];
        crate::json!([x.seq,a.b,a.v,a.stamp,a.kids.len(),x.terminal,x.hp])
    }).collect::<Vec<_>>();
    let stats=crate::json!({"menu":entries,"j":j,"steps":pool.steps,"work":pool.w.receipt(),
        "risk":pool.risk,"columns":q.grid12,"fuel":q.z.fuel,"nodes":q.nodes.len(),
        "commits":q.z.commits,"depth":q.z.distant,"swaps":q.z.swaps,"atoms":pool.atoms,
        "exact":pool.exact,"approx":pool.approx,"deferred":pool.residual,"laws":pool.laws});
    Ok((f.seq.clone(),stats))
}
