// Observation adapter. The model receives only the current public hand and revealed enemy state.
fn view_of(s:Hand)->Board{
    Board{enemies:(0..2).map(|i|Enemy{kind:i.to_string(),hp:s.g.hp[i]as i32,max_hp:50}).collect(),turn:s.g.z as u32}
}
fn front(s:Hand,alloc:&mut Alloc)->(Window,Projection){
    let hp=s.g.hp;
    let live:Vec<_>=hp.iter().map(|v|*v>0).collect();
    let hit=enemy(8,s.g.z).hit;
    let pressure:Vec<i32>=(0..2).map(|i|if live[i]{hit[i]as i32}else{0}).collect();
    let mut options=vec![Vec::new(),Vec::new()];
    let mut fr=Vec::new();
    for p in alloc.options(s,false).iter(){
        if !p.available(hp){continue}
        let d=p.guard as i32;
        let w=p.x.map(|t|t as i32);
        for i in 0..2{
            if !live[i]{continue}
            let x=w[i];let y=w[1-i].min(hp[1-i]as i32);
            let f=&mut options[i];
            if !f.iter().any(|&(a,b,c)|a>=x&&b>=y&&c>=d){
                f.retain(|&(a,b,c)|a>x||b>y||c>d);
                f.push((x,y,d))
            }
        }
        let x=w[0]+w[1];
        if !fr.iter().any(|&(a,b)|a>=x&&b>=d){
            fr.retain(|&(a,b)|a>x||b>d);fr.push((x,d))
        }
    }
    fr.sort_unstable();assert!(!fr.is_empty());
    let z=Projection{id:roster(&view_of(s)),alive_count:live.iter().filter(|x|**x).count()as i32,
                     alive:live,options,due:pressure};
    (Window{hp:hp.iter().sum::<u8>()as i32,attack:z.due.iter().sum(),front:fr},z)
}
struct Chart{
    model:Option<Series>,blur:Option<Series>,pool:Prices,flat:Prices,
    slots:usize,
}
impl Chart {
    fn create(b:&Board,samples:&[Vec<Hand>],bank:&mut Alloc,extra:bool)->Self{
        let mut w=vec![];let mut p=vec![];
        for v in samples{
            let mut x=vec![];let mut y=vec![];
            for h in v{let (u,r)=front(*h,bank);x.push(u);y.push(r)}
            w.push(x);p.push(y);
        }
        let model=Series::build(b,&p,false);
        let blur=if extra{Series::build(b,&p,true)}else{None};
        let (pool,_)=price_fr(&w,0,"live",b.turn,100);
        let (flat,_)=price_fr(&w,0,"flat",b.turn,100);
        Self{model,blur,pool,flat,slots:samples.iter().map(|v|v.len()).sum()}
    }
    fn quote(&self,hp:[u8;2])->[f64;5]{
        let pooled=self.pool.curves[0][hp.iter().sum::<u8>()as usize]as f64/12.;
        let flat=self.flat.curves[0][hp.iter().sum::<u8>()as usize]as f64/12.;
        let price=|model:&Option<Series>|{
            let mut x=0.;let mut n=0;
            if let Some(v)=model{
                for (j,z)in v.tables.iter().enumerate(){
                    if let Some(f)=z.price(0,hp[j]as i32,hp[1-j]as i32){n+=1;x+=f as f64}
                }
            }
            if n==0{(pooled,0.)}else{(x/(12.*n as f64),1.)}
        };
        let (v,c)=price(&self.model);
        [v,price(&self.blur).0,pooled,flat,c]
    }
}
struct Study{
    actual:PairActor,law:Rules,dynamic:Alloc,fixed:Alloc,
}
impl Study{
    fn path(&mut self,mut s:Hand,mut k:Choice,seed:u64,mut y:Option<&mut [Vec<Hand>]>)->(f64,Option<Fight>){
        let origin=s.g.z;
        for _ in 0..60{
            let mut r=uniform(seed,s.g.z+1,1+s.e);let mut draw=None;
            if let Some(g)=consume(8,self.law.a,s,k,|h,p|{r-=p;if r<0.&&draw.is_none(){draw=Some(h)}}){
                if y.is_none(){return(k.paid as f64,Some(g))}
                let mut u=uniform(seed,g.z+1,0);
                let &(h,b,_)=self.law.deal(g.f,g.b).iter().find(|v|{u-=v.2;u<0.}).unwrap();
                s=g.open(8,h,b);
                let index=(g.z-origin-1)as usize;
                y.as_mut().unwrap()[index].push(s);
                if index==7{return (0.,None)}
            }else if let Some(t)=draw{s=t}
            else{assert_eq!(k.y.left(s.g.hp),[0,0]);return (0.,None)}
            k=self.actual.pick(s);
        }
        panic!("turn cap")
    }
    fn one(&mut self,s:Hand,k:Choice,seed:u64,shared:&mut Option<Chart>)->[f64;13]{
        let mut data=vec![vec![];8];let mut replicate=vec![vec![];8];
        for j in 0..12{
            self.path(s,k,seed+4*j,Some(&mut data));
            self.path(s,k,seed+4*(j+16),Some(&mut replicate));
        }
        let b=view_of(s);
        let own=Chart::create(&b,&data,&mut self.dynamic,true);
        let second=Chart::create(&b,&replicate,&mut self.dynamic,false);
        let static_=Chart::create(&b,&data,&mut self.fixed,false);
        let anchor=shared.as_ref().unwrap_or(&own);
        let mut ans=[0.;13];
        for j in 0..12{
            let (paid,after)=self.path(s,k,seed+4*(j+32),None);
            if let Some(g)=after{
                let [target,blur,pool,flat,cover]=own.quote(g.hp);
                let ref_t=self.actual.pre(g,2);
                let mut refreshed=0.;
                for &(h,o,p)in self.law.deal(g.f,g.b).iter(){refreshed+=p*self.actual.pick(g.open(8,h,o)).quote}
                let [fixed,_,pooled,_,_]=static_.quote(g.hp);
                let [same,_,merged,_,_]=anchor.quote(g.hp);
                for (i,v)in [ref_t,refreshed,target,blur,pool,flat,fixed,pooled,same,merged,second.quote(g.hp)[0]].into_iter().enumerate(){
                    ans[i]+=(paid+v)/12.;
                }
                ans[11]+=cover/12.;
            }else{assert!(paid==0.)}
        }
        ans[12]=own.slots as f64;
        if shared.is_none(){*shared=Some(own)}
        ans
    }
}
fn main(){
    let a=std::env::args().nth(1).unwrap().parse().unwrap();
    let mut study=Study{actual:PairActor::new(8,a,13,"D21"),law:Rules::new(a),
                          dynamic:Alloc::default(),fixed:Alloc{frozen:true,..Alloc::default()}};
    for ln in io::stdin().lock().lines(){
        let text=ln.unwrap();
        let mut parts=text.split_whitespace();
        let seed=parts.next().unwrap().parse().unwrap();
        let s=pair_state(&parts.by_ref().take(30).map(|x|x.parse().unwrap()).collect::<Vec<u8>>());
        let mut shared=None;
        for w in parts{
            let choice=opening(s,w.parse().unwrap());
            for x in study.one(s,choice,seed,&mut shared){print!("{:.12} ",x)}
        }
        println!();io::stdout().flush().unwrap()
    }
}
