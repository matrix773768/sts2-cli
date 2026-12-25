// Linked only to the data types, primitive end-of-turn transition, and integer operations.
// Uses physical subsets, individual card transitions and a different denominator per turn.
fn pack(a:u8,f:bool)->B{
    let mut b=[5,4,1,0,0];
    match a{1|4=>b[0]-=1,2|5=>b[1]-=1,3|6=>b[2]-=1,_=>()}
    if a!=0&&!(4..7).contains(&a)&&!f{b[4]=1}
    b
}
fn rest(a:u8,f:bool,h:B)->B{
    let mut b=pack(a,f);
    for j in [0,1,2,4]{b[j]-=h[j]}b
}
fn physical(a:u8,f:bool,b:B)->Hands{
    let n=b.iter().sum::<u8>();
    let (old,b)=if n<5{(b,rest(a,f,b))}else{(Z,b)};
    let mut list=vec![];
    for j in 0..5{for _ in 0..b[j]{list.push(j)}}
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
struct Reader{
    a:u8,base:Vec<U>,unit:Vec<U>,cache:HashMap<(G,B,u8),U>,hands:HashMap<(B,bool),Rc<Hands>>,
    visits:u64,edges:u64,drawn:u64,hit:u64
}
impl Reader{
 fn new(a:u8,t:u8)->Self{
    let mut one=ZERO;one.0[0]=1;
    let mut unit=vec![one];let mut base=vec![one];
    for _ in 0..t{
        let inner=unit.last().unwrap().mul(if a==9||a==10{H}else{1});
        base.push(inner);unit.push(inner.mul(H*4))
    }
    Self{a,base,unit,cache:HashMap::new(),hands:HashMap::new(),visits:0,edges:0,drawn:0,hit:0}
 }
 fn before(&mut self,g:G,b:B,t:u8)->U{
    if t==0{return ZERO}
    if let Some(&v)=self.cache.get(&(g,b,t)){self.hit+=1;return v}
    let a=self.a;
    let list=self.hands.entry((b,g.f)).or_insert_with(||Rc::new(physical(a,g.f,b))).clone();
    let mut val=ZERO;
    for &(h,r,w)in &list.1{
        let v=self.act(g,h,r,t,3,0,false);
        val.plus(v,w*(4*H/list.0))
    }
    self.cache.insert((g,b,t),val);val
 }
 fn act(&mut self,g:G,h:B,b:B,t:u8,e:u8,d:u8,after:bool)->U{
    self.visits+=1;
    let a=self.a;
    let scale=if after{self.unit[t as usize-1]}else{self.base[t as usize]};
    let (mut y,damage)=advance(g,d);
    let mut q=ZERO;
    if t!=1{
        if g.i==4{
            y.m=(g.m+1)%3;q=self.before(y,b,t-1);
            y.m=(g.m+2)%3;q.plus(self.before(y,b,t-1),1);q.half()
        }else{q=self.before(y,b,t-1)}
    }
    if !after&&(a==9||a==10){q=q.mul(H)}
    if damage!=0{q.plus(scale,damage as u64)}
    if e==0{return q}
    for j in [0,1,2,4]{
        if h[j]==0{continue}
        let id=match j{0=>13,1=>14,2=>15,_=>a};
        let cost=match id{7=>3,3|12|15=>2,_=>1};
        if cost>e{continue}
        let atk=match id{1|9=>9,13=>6,15=>8,3=>10,7=>32,8=>5,_=>0};
        let mut def=match id{2|10=>8,14|8=>5,12=>30,_=>0};
        if g.i==6&&g.w!=0{def=def*3/4}
        let mut hh=h;hh[j]-=1;
        for k in 0..if atk>0{2}else{1}{
            if g.h[k]==0&&atk>0{continue}
            self.edges+=1;
            let mut next=g;let mut block=d+def;let mut loss=0;
            if atk>0{
                let modifier=if g.i==4&&g.w!=0{15}else if g.i==3&&g.m!=0{14}else{20};
                let hit=(((atk+if a==11&&g.f{2}else{0})as u16)*modifier*(if g.v[k]==0{2}else{3})/40)as u8;
                let absorb=hit.min(g.q[k]);next.q[k]-=absorb;next.h[k]=next.h[k].saturating_sub(hit-absorb);
                if id==3||id==15{next.v[k]+=if id==3{3}else{2}}
                if g.i==5&&(g.m as usize+3-k)%3==1{let left=block.min(2);loss=2-left;block-=left}
            }
            if id==11||id==12{next.f=true}
            let mut v=ZERO;
            if next.h!=[0,0]{
                if id==9||id==10{
                    assert!(!after);
                    let pool=if b==Z{rest(a,true,hh)}else{b};
                    let n=pool.iter().sum::<u8>()as u64;assert!(n>0&&H%n==0);
                    for l in 0..5{if pool[l]>0{
                        self.drawn+=1;let mut r=pool;r[l]-=1;let mut u=hh;u[l]+=1;
                        v.plus(self.act(next,u,r,t,e-cost,block,true),pool[l]as u64*(H/n))
                    }}
                }else{v=self.act(next,hh,b,t,e-cost,block,after)}
            }
            if loss!=0{v.plus(scale,loss as u64)}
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
        let g=G{i:x[3],h:[x[4],x[5]],v:[x[6],x[7]],m:x[8],s:x[9],w:x[10],q:[x[11],x[12]],f:x[13]!=0};
        let value=z.before(g,x[14..19].try_into().unwrap(),t);
        println!("{} {} {} {} {} {} {}",value.text(),z.unit[t as usize].text(),z.visits,z.edges,z.drawn,z.hit,z.cache.len());
        io::stdout().flush().unwrap();
    }
}
