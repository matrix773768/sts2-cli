// Linked only to the data types, primitive end-of-turn transition, and integer operations.
// Uses physical subsets, individual card transitions and a different denominator per turn.
fn rest(a:u8,f:u8,h:B)->B{
    let mut b=[5,4,1,0,0,0,0,0,0,0];
    let arr:[&[usize];32]=[&[],&[4],&[5],&[6],&[7],&[8],&[9],&[4,4],&[4,5],&[4,6],&[4,7],&[4,8],&[4,9],&[5,5],&[5,6],&[5,7],&[5,8],&[5,9],&[6,6],&[6,7],&[6,8],&[6,9],&[7,7],&[7,8],&[7,9],&[8,8],&[8,9],&[9,9],&[],&[4,4,4],&[4,4,7],&[5,6,8]];
    if a==28{b[2]=0}
    for &j in arr[a as usize]{b[j]+=1}
    b[8]-=f/3;b[9]-=f%3;
    for j in 0..10{if j!=3{b[j]-=h[j]}}b
}
fn physical(a:u8,f:u8,b:B)->Hands{
    let n=b.iter().sum::<u8>();
    let (old,b)=if n<5{(b,rest(a,f,b))}else{(Z,b)};
    let mut list=vec![];
    for j in 0..10{for _ in 0..b[j]{list.push(j)}}
    let mut map=std::collections::BTreeMap::new();let mut total=0;
    for subset in 0..(1u32<<list.len()){
        if subset.count_ones()+old.iter().sum::<u8>()as u32!=5{continue}
        let mut h=old;let mut tail=b;
        for (k,&id) in list.iter().enumerate(){if (subset>>k)&1!=0{h[id]+=1;tail[id]-=1}}
        *map.entry((h,tail)).or_insert(0)+=1;total+=1;
    }
    assert!(total>0&&H%total==0);
    (total,map.into_iter().map(|((h,b),w)|(h,b,w)).collect())
}
// The second pass carries both endpoints, with its own scaling and no pruning.
#[derive(Clone,Copy)]
struct Both(U,U);
const WON:Both=Both(ZERO,ZERO);
const LIMIT:Both=Both(ZERO,INF);
impl Both {
    fn plus(&mut self,z:Both,n:u64){self.0.plus(z.0,n);self.1.plus(z.1,n)}
    fn mul(self,n:u64)->Self{Self(self.0.mul(n),self.1.mul(n))}
    fn half(&mut self){self.0.half();self.1.half()}
    fn min(self,r:Self)->Self{Self(self.0.min(r.0),self.1.min(r.1))}
    fn pay(&mut self,s:U,n:u64){self.0.plus(s,n);self.1.plus(s,n)}
}
struct Reader{
    a:u8,base:Vec<[U;4]>,nd:usize,unit:Vec<U>,cache:HashMap<(G,B,u8),Both>,hands:HashMap<(B,u8),Rc<Hands>>,
    visits:u64,edges:u64,drawn:u64,hit:u64
}
impl Reader{
 fn new(a:u8,t:u8)->Self{
    let mut one=ZERO;one.0[0]=1;
    let mut unit=vec![one];let mut base=vec![];
    let b=rest(a,0,Z);let nd=match b[6]+b[7]{0=>0,1=>1,_=>3};
    for _ in 0..t{
        let mut v=[*unit.last().unwrap();4];
        for k in (0..nd).rev(){v[k]=v[k+1].mul(2520)}
        base.push(v);unit.push(v[0].mul(H*4))
    }
    Self{a,nd,base,unit,cache:HashMap::default(),hands:HashMap::default(),visits:0,edges:0,drawn:0,hit:0}
 }
 fn before(&mut self,g:G,b:B,t:u8)->Both{
    if t==0{return LIMIT}
    if let Some(&v)=self.cache.get(&(g,b,t)){self.hit+=1;return v}
    let a=self.a;
    let list=self.hands.entry((b,g.f)).or_insert_with(||Rc::new(physical(a,g.f,b))).clone();
    let mut val=WON;
    for &(h,r,w)in &list.1{
        let v=self.act(g,h,r,t,3,0,0,false);
        val.plus(v,w*(4*H/list.0))
    }
    self.cache.insert((g,b,t),val);val
 }
 fn act(&mut self,g:G,h:B,b:B,t:u8,e:u8,d:u8,after:usize,report:bool)->Both{
    self.visits+=1;
    let a=self.a;
    let scale=self.base[t as usize-1][after];
    let (mut y,damage)=advance(g,d);
    let mut q=LIMIT;
    if t!=1{
        if g.i==4&&(g.s==0||g.m==2){
            y.m=(g.m+1)%3;q=self.before(y,b,t-1);
            y.m=(g.m+2)%3;q.plus(self.before(y,b,t-1),1);q.half()
        }else{q=self.before(y,b,t-1)}
    }
    for _ in after..self.nd{q=q.mul(2520)}
    if damage!=0{q.pay(scale,damage as u64)}
    if report{print!(" E {} {}",q.0.text(),q.1.text())}if e==0{return q}
    for j in [0,1,2,4,5,6,7,8,9]{
        if h[j]==0{continue}
        let id=match j{0=>13,1=>14,2=>15,_=>j+3};
        let cost=match id{7=>3,3|12|15=>2,_=>1};
        if cost>e{continue}
        let atk=match id{1|9=>9,13=>6,15=>8,3=>10,7=>32,8=>5,_=>0};
        let mut def=match id{2|10=>8,14|8=>5,12=>30,_=>0};
        if g.i==18&&g.m==2{def=def*3/4}
        let mut hh=h;hh[j]-=1;
        for k in 0..if atk>0{2}else{1}{
            if g.h[k]==0&&atk>0{continue}
            self.edges+=1;
            let mut next=g;let mut block=d+def;let mut loss=0;
            if atk>0{
                let hit=((atk+(g.f/3)*2)*(if g.v[k]==0{2}else{3}))/2;
                let absorb=hit.min(g.q[k]);next.q[k]-=absorb;next.h[k]=next.h[k].saturating_sub(hit-absorb);
                if id==15{if g.w==1&&(g.i==0||g.i==18){next.w=0}else{next.v[k]+=2}}
            }
            if id==11{next.f+=3}if id==12{next.f+=1}
            let mut v=WON;
            if next.h!=[0,0]{
                if id==9||id==10{
                    assert!(after<self.nd);
                    let pool=if b==Z{let mut tmp=rest(a,next.f,hh);tmp[j]-=1;tmp}else{b};
                    let n=pool.iter().sum::<u8>()as u64;assert!(n>0&&2520%n==0);
                    for l in 0..10{if pool[l]>0{
                        self.drawn+=1;let mut r=pool;r[l]-=1;let mut u=hh;u[l]+=1;
                        v.plus(self.act(next,u,r,t,e-cost,block,after+1,false),pool[l]as u64*(2520/n))
                    }}
                }else{v=self.act(next,hh,b,t,e-cost,block,after,false)}
            }
            if loss!=0{v.pay(scale,loss as u64)}
            if report{
                let c=b"SDBCHIPRFV"[j]as char;
                if atk>0{print!(" {}{} {} {}",c,k,v.0.text(),v.1.text())}
                else{print!(" {} {} {}",c,v.0.text(),v.1.text())}
            }
            q=q.min(v)
        }
    }
    q
 }
}
fn main(){
    let mut reader=None;
    for line in io::stdin().lock().lines(){
        let x:Vec<u8>=line.unwrap().split_whitespace().map(|v|v.parse().unwrap()).collect();
        let t=x[2];
        if x[0]!=0{reader=Some(Reader::new(x[1],t))}
        let z=reader.as_mut().unwrap();
        let g=G{i:x[3],h:[x[4],x[5]],v:[x[6],x[7]],m:x[8],s:x[9],w:x[10],q:[x[11],x[12]],f:x[13]};
        let b=x[14..24].try_into().unwrap();
        let (value,den)=if x.len()==24{(z.before(g,b,t),z.unit[t as usize])}
            else{(z.act(g,x[24..34].try_into().unwrap(),b,t,x[34],x[35],0,true),z.base[t as usize-1][0])};
        println!(" = {} {} {} {} {} {} {} {}",value.0.text(),value.1.text(),den.text(),z.visits,z.edges,z.drawn,z.hit,z.cache.len());
        io::stdout().flush().unwrap();
    }
}
