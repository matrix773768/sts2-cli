// Count lanes 0..9: Strike, Defend, Bash, Bane, Rage, Twin, unused, Shrug, Blood, Inflame.
// f bit 1 = +2 strength, bit 0 = +3 rage for this turn. No auxiliary allocation.
fn deck(a:u8)->B {
    assert!(a<32);
    [5,4,1,1,a&1,(a>>1)&1,0,(a>>2)&1,(a>>3)&1,a>>4]
}
fn fresh(a:u8,f:u8,r:B)->B {
    let mut z=deck(a);z[3]=r[3];z[9]-=f>>1;sub(z,r)
}
#[derive(Copy,Clone,Default,Debug)]
struct Slot {op:Effect,k:usize,code:u32,count:u8,flag:u8}
#[derive(Default)]
struct Program {slots:[Slot;8],len:usize}
impl Program {
    fn lower(cards:B)->Self {
        let mut p=Self::default();
        for (k,kind,code,cost,power,block,flag) in [
            (0,0,1,1,6,0,0),(1,1,5,1,0,5,0),(2,2,3,2,8,0,0),
            (4,28,7,0,0,0,1),(5,12,9,1,5,0,2),(7,7,13,1,0,8,0),
            (8,10,14,0,0,0,8),(9,8,15,1,0,0,16)]{
            if cards[k]==0{continue}
            p.slots[p.len]=Slot{op:effect(kind,0,cost,power,block,false),k,code,count:cards[k],flag};
            p.len+=1
        }
        p
    }
    fn apply(g:G,e:u8,d:u8,s:Slot,j:usize)->(G,u8,u8,u8) {
        let op=s.op;
        let mut y=g;let mut left=e-op.fee;let mut guard=d+op.guard;
        let mut paid=0;
        match s.k {
            4=>{y.f|=1},
            9=>{assert!(g.f<2);y.f|=2},
            8=>{paid=3;left+=2},
            _=>()
        }
        if op.base!=0 {
            assert!(y.h[j]>0);
            let n=strike_points((op.base+(g.f&2)).into(),100,g.v[j]!=0);
            for _ in 0..op.hits{(y.h[j],y.q[j])=absorb(y.h[j],y.q[j],n);}
            if op.vulnerable>0 {
                if g.i==0 && g.w!=0 {y.w=0} else {y.v[j]+=op.vulnerable}
            }
            guard+=3*(g.f&1)
        }
        (y,left,guard,paid)
    }
    fn emit(&self,g:G,e:u8,d:u8,prefix:u32,spent:B,out:&mut Vec<Out>,mask:u8,len:u8){
        let (next,loss)=advance(g,d);
        let paid=spent[8]*3;
        out.push(Out{g:next,word:prefix+6,c:paid+loss,need:spent,reveal:false,e:0,d:0});
        if len==5{return}
        for &slot in &self.slots[..self.len] {
            let Slot{op,k,count,code,flag}=slot;
            if op.fee>e||spent[k]>=count||flag & !mask!=0 {continue}
            // Blood commutes to the front before a reveal in the supported domain.
            // Decline it at <=3 real HP in the root. Rage may precede any attack.
            if k==8 && len>0 || k==4 && spent[0]+spent[2]+spent[5]>0 {continue}
            let mut need=spent;need[k]+=1;
            for j in 0..if op.base==0{1}else{2}{
                if op.base!=0 && g.h[j]==0{continue}
                let (y,left,guard,c)=Self::apply(g,e,d,slot,j);
                let word=prefix+code+j as u32;
                if y.h==[0,0] {
                    out.push(Out{word,need,g:G::default(),c:paid+c,reveal:false,e:0,d:0})
                }else if op.draw!=0{
                    out.push(Out{word,need,g:y,c:paid+c,reveal:true,e:left,d:guard})
                }else{
                    self.emit(y,left,guard,word<<4,need,out,mask,len+1)
                }
            }
        }
    }
    // Differential port uses the same effects and chance operators as search.
    fn probe(&self,a:u8,g:G,h:B,b:B,e:u8,d:u8,hp:u8,code:u32){
        let mut out=Vec::new();
        let (cost,den)=if code==6{
            let (mut y,c)=advance(g,d);
            if c>=hp {(hp,1)}else{
                let list=hands(a,y.f,b);
                let variants=if y.i==4 && (y.s==0||y.m==2){7 & !(1<<y.m)}else{0u8};
                for k in 0..3{
                    if variants==0{if k>0{break}}else if variants&(1<<k)==0{continue}else{y.m=k}
                    for &(hh,r,w)in &list.1{out.push((y,hh,r,3,0,w))}
                }
                (c,list.0*if variants==0{1}else{2})
            }
        }else{
            let slot=self.slots[..self.len].iter().find(|z|z.code==code || z.op.base>0 && z.code+1==code).unwrap();
            let (y,ee,dd,c)=Self::apply(g,e,d,*slot,(code-slot.code)as usize);
            let mut hh=h;hh[slot.k]-=1;
            if c>=hp||y.h==[0,0] {(c.min(hp),1)}else if slot.op.draw==0{
                out.push((y,hh,b,ee,dd,1));(c,1)
            }else{
                let pool=midpool(a,y.f,hh,b);
                for j in 0..10{if pool[j]>0{
                    let mut x=hh;x[j]+=1;let mut z=pool;z[j]-=1;
                    out.push((y,x,z,ee,dd,pool[j]as u64))
                }}
                (c,pool.iter().sum::<u8>()as u64)
            }
        };
        print!("{} {} {}",cost,den,out.len());
        for (y,h,b,e,d,w) in out {
            print!(" {}",w);
            for v in [y.i,y.h[0],y.h[1],y.v[0],y.v[1],y.m,y.s,y.w,y.q[0],y.q[1],y.f].iter().chain(&h).chain(&b).chain(&[e,d]){print!(" {}",v)}
        }
        println!();io::stdout().flush().unwrap();
    }
}
fn midpool(a:u8,f:u8,kept:B,b:B)->B {
    if b!=Z{return b}
    let mut x=fresh(a,f,kept);x[7]-=1;x
}
