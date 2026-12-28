// A candidate is exactly the public commitment returned by TREE. Bounds refer
// to the full legal continuation after it, never to TREE's restricted menu.
use proof5::{Q as UNIT6,INF as TOP6};
fn milli6(x:u64)->f64{if x==TOP6{f64::INFINITY}else{x as f64*(1000./UNIT6 as f64)}}
fn charge6(f:Front)->u64{u64::from(f.spent)*UNIT6}
#[derive(Clone,Copy)]
struct Atom6{
    s:State,w:u64,lo:u64,hi:u64,b:u8,t:u8,worst:u32,round:u8,
}
impl Atom6{
    fn new(s:State,w:u64)->Self{
        Self{s,w,lo:0,hi:if s.won(){0}else{TOP6},b:0,t:0,worst:0,round:0}
    }
    fn absorb(&mut self,band:proof5::Band,b:u8,t:u8){
        self.lo=self.lo.max(band.lo);
        if band.hi<self.hi{
            self.hi=band.hi;self.b=b;self.t=t;self.worst=band.worst
        }
        assert!(self.lo<=self.hi)
    }
}
struct Act6{
    id:usize,f:Front,old:f64,den:u64,law:Vec<Atom6>,lo:u64,hi:u64,worst:u32,
    lower:u128,upper:u128,missing:u64,visits:u64,
}
impl Act6{
    fn make(g:&Game,id:usize,f:Front,old:f64,atoms:usize)->Self{
        let mut law=vec![];
        let mut den=0;
        if f.m.state.won(){den=1;law.push(Atom6::new(f.m.state,1))}
        else if let Some((d,raw))=proof5::mass(g,f.m,atoms){
            den=d;
            let mut map=HashMap::<State,usize>::default();
            for (s,w) in raw{
                if let Some(&j)=map.get(&s){law[j].w+=w}
                else{map.insert(s,law.len());law.push(Atom6::new(s,w))}
            }
        }
        // Stable public scheduling. No state hash or physical ticket is an ordering key.
        law.sort_by_key(|q|std::cmp::Reverse(q.w));
        let missing=law.iter().filter(|a|a.hi==TOP6).map(|a|a.w).sum();
        let mut r=Self{id,f,old,den,law,lo:charge6(f),hi:TOP6,worst:f.spent,
            lower:0,upper:0,missing,visits:0};
        r.refresh();r
    }
    fn refresh(&mut self){
        if self.den==0{return}
        let d=self.den as u128;
        self.lo=charge6(self.f)+u64::try_from(self.lower/d).unwrap();
        if self.missing==0{self.hi=charge6(self.f)+u64::try_from(self.upper.div_ceil(d)).unwrap()}
        assert!(self.lo<=self.hi)
    }
    fn advance(&mut self,k:usize,dp:&mut proof5::Stage,g:&Game,h:u8){
        let a=&mut self.law[k];
        if a.lo==a.hi||a.round>h{return}
        let (b,t)=[(12,0),(14,1),(16,2)][h as usize];
        let prior=*a;
        let eval=dp.solve(g,(a.s,b,t));
        a.absorb(eval,b,t);a.round=h+1;
        self.visits+=1;
        self.lower+=u128::from(a.lo-prior.lo)*u128::from(a.w);
        if a.hi<prior.hi{
            if prior.hi==TOP6{self.missing-=a.w;self.upper+=u128::from(a.hi)*u128::from(a.w)}
            else{self.upper-=u128::from(prior.hi-a.hi)*u128::from(a.w)}
            self.worst=self.worst.max(self.f.spent+a.worst)
        }
        self.refresh()
    }
    fn project(&self,x:f64,upper:bool)->f64{
        let y=x.max(milli6(self.lo));
        if upper{y.min(milli6(self.hi))}else{y}
    }
}
// Signed differences use a common denominator and outward bounds on the
// remaining terms. They are diagnostics about optimal continuation only.
fn diff6(a:&Act6,b:&Act6)->Option<(u128,u128,i128,bool)>{
    if a.den==0||b.den==0{return None}
    let d=u128::from(a.den)*u128::from(b.den);
    if d>1_000_000_000_000_000_000{return None}
    let mut overlap=0u128;
    let mut map=HashMap::default();
    for u in &b.law{map.insert(u.s,*u);}
    let mut total=(charge6(a.f)as i128-charge6(b.f)as i128)*d as i128;
    let mut finite=true;
    for u in &a.law{
        let p=u.w as u128*b.den as u128;
        let o=map.remove(&u.s);
        let q=o.map_or(0,|v|v.w as u128*a.den as u128);
        overlap+=p.min(q);
        let up=u.hi.min(o.map_or(TOP6,|v|v.hi));
        let low=u.lo.max(o.map_or(0,|v|v.lo));
        if p>q && up==TOP6{finite=false}
        else if p>q{total+=(p-q)as i128*up as i128}
        else{total-=(q-p)as i128*low as i128}
    }
    for v in map.values(){total-=i128::from(v.w)*i128::from(a.den)*i128::from(v.lo)}
    Some((overlap,d,total,finite))
}
#[derive(Clone,Copy)]
struct Limits6{mode:u8,cap:u64,tries:usize,top:usize,atoms:usize,depth:u8,gate:u8,threshold:u64}
impl Limits6{
    fn read(x:&mut Tokens)->Self{
        let q=Self{mode:num(x),cap:num(x),tries:num(x),top:num(x),atoms:num(x),depth:num(x),gate:num(x),threshold:num(x)};
        assert!(q.mode<=6&&q.cap<=240000&&q.tries<=32&&q.top<=32&&q.atoms<=8192&&q.depth<=2&&q.gate<=5);
        q
    }
}
fn used6(dp:&proof5::Stage)->u64{dp.m.nodes.max(dp.m.rows.div_ceil(22))}
fn pair6(z:&[Act6],hp:u32)->Option<usize>{
    (1..z.len()).filter(|&i|z[i].hi<z[0].lo&&z[i].worst<hp).min_by_key(|&i|z[i].hi)
}
fn pre6(g:&Game,s:State,f:Front)->Front{
    if s.x[CHOICE]==REDRAW{boundary(g,s,f)}else{f}
}
fn pickset6(q:&Search2,lim:Limits6)->Vec<Act6>{
    let r=&q.nodes[0];let s=q.states[0].s;let g=q.data.p.game;
    let b=q.commit();
    let mut ids:Vec<_>=(0..r.acts.len()).collect();
    ids.sort_by_key(|&i|{
        let a=&r.acts[i];
        let retarget=a.f.len==b.len&&a.f.path!=b.path&&a.v<=r.price()+350.&&
            a.f.path.to_le_bytes().iter().zip(b.path.to_le_bytes()).all(|(&x,y)|
                x==y || (x>0&&x<=64&&y>0&&y<=64&&(x-1)/4==(y-1)/4));
        (i!=r.win,lim.mode==6&&!retarget,scaled_t(a.v),i)
    });
    let mut out:Vec<Act6>=vec![];
    for i in ids{
        let x=&r.acts[i];let f=pre6(g,s,x.f);
        if out.iter().any(|a|(a.f.path,a.f.len)==(f.path,f.len)){continue}
        out.push(Act6::make(g,i,f,x.v,lim.atoms));
        if out.len()==lim.top{break}
    }
    assert_eq!((out[0].f.path,out[0].f.len),(b.path,b.len));
    out
}
// Alternate the incumbent and contenders. Preserve every partial mass sum,
// table and policy as another candidate tightens the cutoff. A level skip
// never certifies an unexpanded outcome.
fn sweep6(g:&Game,acts:&mut [Act6],dp:&mut proof5::Stage,lim:Limits6,hp:u32,
          step:usize,log:u8,start:Instant,allocation:u64)->Option<usize>{
    let mut threshold=TOP6;
    let mut order:Vec<_>=(0..acts.len()).collect();
    for h in 0..=lim.depth{
        if h>0{
            order.sort_by_key(|&i|(i==0,acts[i].missing,scaled_t(acts[i].old),i));
        }else if lim.mode==2||lim.mode==6||lim.mode==5{
            order.rotate_left(1);
        }
        if lim.mode==6 && order.len()>1{
            let k=order.iter().position(|&i|i==0).unwrap();
            order.remove(k);order.insert(1,0);
        }
        for &i in &order{
            if used6(dp)>=allocation{return None}
            if acts[i].lo==acts[i].hi||acts[i].den==0{continue}
            if i!=0&&acts[i].lo>=threshold{continue}
            if lim.mode==6 && i!=0 && acts[i].lo==charge6(acts[i].f)
                && milli6(acts[i].lo)>acts[0].old+500.{continue}
            let mut rank:Vec<_>=(0..acts[i].law.len()).collect();
            if h>0{
                let first=i==0;
                rank.sort_by_key(|&k|{
                    let v=acts[i].law[k];
                    (v.hi!=TOP6,std::cmp::Reverse(v.w),if first{v.lo}else{0})
                })
            }
            for k in rank{
                if used6(dp)>=allocation{break}
                let a=&mut acts[i];
                if a.law[k].hi==a.law[k].lo{continue}
                a.advance(k,dp,g,h);
                threshold=threshold.min(a.hi);
                if i==0&&a.lo>threshold{break}
                if i>0&&a.lo>=threshold{break}
            }
            let a=&acts[i];
            if log>0{
                println!("M {step} {h} {} {} {} {} {} {} {} {} {} {} {}",a.id,a.lo,a.hi,
                    a.visits,a.den,a.missing,dp.m.nodes,dp.m.edges,dp.m.rows,dp.m.hits,start.elapsed().as_nanos())
            }
            if let Some(id)=pair6(acts,hp){return Some(id)}
        }
    }
    pair6(acts,hp)
}
