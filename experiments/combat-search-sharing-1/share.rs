// Retrospective backup of an already committed H tree. Array indices identify
// a particular search node, never a hidden game order. Values are milli-HP.
struct ViewSS{
    prices:Vec<f64>, best:Vec<usize>, root:Vec<f64>,
    counts:[usize;9], usage:[f64;10]
}
#[derive(Clone,Copy)]
struct HintSS{
    known:bool, ready:bool, mutable:bool, b:f64, d:f64,
    p:f64, g:f64, via:f64, lo:f64, hi:f64
}
impl Search2<'_>{
 fn info_ss(&self,q:&Credit,v:&ViewSS)->HintSS{
    let p=q.law.t.physical;
    let (any,all,free,delta,lo,hi)=if q.link==NIL{
        (false,false,false,0.,0.,0.)
    }else{
        let kid=&self.nodes[q.link];
        let any=kid.acts.iter().any(Move2::open);
        let all=any&&kid.acts.iter().all(|f|!f.need());
        (any,all,kid.lo+1e-8<kid.hi,v.prices[q.link]-q.init,kid.lo,kid.hi)
    };
    HintSS{known:any,ready:all,mutable:free,b:q.init,d:delta,p,g:q.law.p-p,
        via:q.law.t.via,lo,hi}
 }
 fn convey_ss(&self,a:&Move2,v:&mut ViewSS,mode:u64)->f64{
    if !a.open(){return a.b}
    let mut sum=a.f.spent as f64*1000.;
    let rows=a.kids.iter().map(|q|self.info_ss(q,v)).collect::<Vec<_>>();
    let full=rows.iter().filter(|q|q.ready).count();
    let permissive=matches!(mode,8|9|10|14);
    let donors=rows.iter().filter(|q|q.ready||permissive&&q.known).collect::<Vec<_>>();
    let n=donors.len();
    let mut by=0.;let mut dy=0.;
    for q in &donors{by+=q.b;dy+=q.d}
    if n>0{by/=n as f64;dy/=n as f64;}
    v.counts[0]+=1;
    if rows.len()>1{
        v.counts[1]+=1;v.counts[2]+=usize::from(n>0);
        v.counts[3]+=usize::from(full>0);v.counts[4]+=usize::from(n>=2);
    }
    let mut applied=false;
    for q in &rows{
        let local=q.d.clamp(-3000.,3000.);
        let mut point=q.d;let mut proxy=local;
        match mode{
            1=>proxy=0.,
            2=>{},
            3=>proxy=q.d,
            _=>{
                let source=q.ready||(permissive&&q.known);
                // A confirmed deep quote may also describe its own unobserved
                // tail. This is an estimate, and never enters a rule bound.
                if source&&!matches!(mode,11|12|17|18){
                    proxy=if matches!(mode,13|16){q.d.clamp(-9000.,9000.)}else{q.d}
                }
                if n>0&&!q.known&&q.mutable&&!matches!(mode,15|16){
                    let shift=match mode{
                        5|9|11=>dy,
                        6|7|10|14=>{
                            // An inexpensive local linear predictor. The signed
                            // residual is pooled within one chance law only.
                            let mut num=0.;let mut den=0.;
                            for (i,h)in donors.iter().enumerate(){
                                let wt=1./(1.+((h.b-q.b)/10000.).powi(2));
                                let r=if mode==7{donors[(i+1)%n].d}else{h.d};
                                num+=wt*(r-0.35*(q.b-h.b));
                                den+=wt;
                            }
                            num/den
                        },
                        _=>dy-0.5*(q.b-by)
                    };
                    let val=if matches!(mode,13|17){shift.clamp(-9000.,9000.)}
                      else if mode==18{shift.clamp(-3000.,3000.)}else{shift};
                    point=(q.b+val).max(q.lo).min(q.hi)-q.b;
                    proxy=point;
                    if mode==14{point=0.}
                    applied=true;
                    v.counts[5]+=1;
                    v.usage[0]+=q.p;v.usage[1]+=q.g;
                    v.usage[2]+=0.001*(q.p*point.abs()+q.g*proxy.abs());
                }
            }
        }
        let value=q.p*(q.via+q.b+point)+q.g*(q.via+q.b+proxy);
        assert!(value.is_finite()&&q.g>=-1e-10&&value>=-1e-5);
        sum+=value;
    }
    v.counts[6]+=usize::from(applied);
    assert!(sum>=a.lo-1e-4&&sum<=a.hi+1e-4);
    sum
 }
 fn reverse_ss(&self,mode:u64)->ViewSS{
    assert!(self.pool12.is_some()&&self.flags_d&7==7);
    let n=self.nodes.len();
    let mut v=ViewSS{prices:vec![0.;n],best:vec![0;n],root:vec![],counts:[0;9],usage:[0.;10]};
    for (i,node) in self.nodes.iter().enumerate().rev(){
        let mut low=f64::INFINITY;
        for (j,a)in node.acts.iter().enumerate(){
            let val=self.convey_ss(a,&mut v,mode);
            if mode==2{assert!((val-a.v).abs()<1e-4)}
            if val<low-1e-8{low=val;v.best[i]=j}
            if i==0{v.root.push(val)}
        }
        v.prices[i]=low;
        if i>0&&v.best[i]!=node.win{v.counts[7]+=1}
    }
    v
 }
 // Reach diagnostics use physical mass along the selected path only.
 // Exposure to an attack intention is counted at the outgoing end turn.
 fn exposure_ss(&self,i:usize,j:usize,m:f64,v:&ViewSS,bits:usize,z:&mut[f64;13]){
    let n=&self.nodes[i];let a=&n.acts[j];
    if !a.open(){z[if a.f.m.state.won(){0}else{1}]+=m;return}
    let f=&self.pool12.as_ref().unwrap().fronts[a.f.path as usize];
    let end=matches!(f.op.run,crate::Action::EndTurn);
    let exposed=end&&crate::por9::incoming(&crate::board(&f.before.s))>0;
    let have=a.kids.iter().any(|q|self.info_ss(q,v).ready);
    for q in &a.kids{
        let h=self.info_ss(q,v);
        let p=m*h.p;let g=m*h.g;
        z[2]+=g;
        let flags=[end,exposed,end&&(bits&1!=0),h.via>0.||a.f.spent>0,
            q.link!=NIL&&self.nodes[q.link].free()&&(end||bits&1!=0)];
        let mut next=bits;
        for(k,flag)in flags.iter().enumerate(){
            if *flag&&bits&(1<<k)==0{z[k+3]+=p;next|=1<<k}
        }
        if have&&!h.known&&h.mutable{z[8]+=p+g}
        if h.known{z[9]+=g}
        if h.ready{z[10]+=g}
        if h.known&&bits&(1<<5)==0{z[11]+=p;next|=1<<5;}
        if have&&bits&(1<<6)==0{z[12]+=p;next|=1<<6;}
        if q.link==NIL{z[0]+=p}else if p>0.{self.exposure_ss(q.link,v.best[q.link],p,v,next,z)}
    }
 }
 fn transport_ss(&mut self,index:u64){
    if self.pool12.is_none(){return}
    let selected=opt_d("SS1_MODE",0);
    let test=opt_d("SS1_PANEL",0);
    let mut modes=if test==0{vec![]}else{vec![1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18]};
    if selected>0&&!modes.contains(&selected){modes.push(selected)}
    if modes.is_empty(){return}
    let mut entries=Vec::new();
    let mut memo=std::collections::HashMap::new();
    let mut saved=None;
    for mode in modes{
        let tick=Instant::now();
        let v=self.reverse_ss(mode);
        let elapsed=tick.elapsed().as_nanos();
        if test!=0{
            let pre=v.best[0];let a=&self.nodes[0].acts;
            let costs=v.root.iter().map(|&x|scaled_t(x)as f64*1e-9).collect::<Vec<_>>();
            let mut coverage=[0.;13];
            self.exposure_ss(0,pre,1.,&v,0,&mut coverage);
            assert!((coverage[..3].iter().sum::<f64>()-1.).abs()<1e-7);
            let mut grid=vec![];
            let pool=self.pool12.as_mut().unwrap();let before=pool.steps;
            let post=if a.len()<2||a[pre].f.m.state.won()&&!loss(&a[pre].f.m.state){pre}else{
                correction12(&mut grid,pre,&costs,index,|i,salt|{
                    *memo.entry((i,salt)).or_insert_with(||pool.sample(a[i].f.path as usize,salt))
                })
            };
            pool.steps=before;
            entries.push(serde_json::json!([mode,pre,post,costs,v.counts,v.usage,coverage,elapsed,grid.len()]));
        }
        if mode==selected{saved=Some(v)}
    }
    if test!=0{self.note_ss=serde_json::Value::Array(entries);}
    if let Some(v)=saved{
        let r=&mut self.nodes[0];
        for (j,a)in r.acts.iter_mut().enumerate(){a.v=v.root[j];}
        r.win=v.best[0];
    }
 }
}
