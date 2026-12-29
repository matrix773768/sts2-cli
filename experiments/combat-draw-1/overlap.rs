//! Exact two-draw laboratory. All sums are integers; cards in a type are exchangeable here.
use std::collections::HashMap;
use std::time::Instant;
use std::hint::black_box as opaque;
use std::io::Write;
type H=[u8;16];
type VecHP=[i64;62];
type Menu=Vec<(usize,i64)>;
fn comb(n:u8,k:u8)->i64{
 if n<k{return 0}
 (1..=k as i64).fold(1,|p,j|p*(n as i64-j+1)/j)
}
fn enumerate(left:&H,k:u8,i:usize,h:H,w:i64,out:&mut Vec<(H,i64)>){
 if k==0{out.push((h,w));return}
 if i==16{return}
 for v in 0..=left[i].min(k){
   let mut a=h;a[i]=v;
   enumerate(left,k-v,i+1,a,w*comb(left[i],v),out)
 }
}
fn subsets(h:H,i:usize,t:H,v:&mut Vec<H>){
 if i==16{v.push(t);return}
 for j in 0..=h[i]{let mut a=t;a[i]=j;subsets(h,i+1,a,v)}
}
fn contained(t:&H,h:&H)->bool{(0..16).all(|i|t[i]<=h[i])}
fn option(t:H)->Option<(usize,i64)>{
 let(mut e,mut d,mut g)=(0,0,0);
 for(j,k)in t.into_iter().enumerate(){
   let (a,b,c)=[(1,6,0),(1,9,0),(2,15,0),(1,0,5),(1,0,8),(1,5,5),(1,0,0)][j%7];
   e+=a*k as usize;d+=b*k as usize;g+=c*k as i64;
 }
 if e<=3{Some((d,g))}else{None}
}
fn finish(v:&mut Menu){v.sort_unstable();v.dedup()}
fn one(h:H)->Menu{
 let mut v=vec![];subsets(h,0,[0;16],&mut v);
 let mut q:Vec<_>=v.into_iter().filter_map(option).collect();finish(&mut q);q
}
struct Data{deck:H,h:Vec<(H,i64)>,i:HashMap<H,usize>,d:Vec<usize>,l:Vec<i64>,den:i64}
fn data(n:&[u8])->Data{
 let mut deck=[0;16];deck[..n.len()].copy_from_slice(n);
 let mut h=vec![];enumerate(&deck,5,0,[0;16],1,&mut h);
 let i=h.iter().enumerate().map(|(i,(h,_))|(*h,i)).collect::<HashMap<_,_>>();
 let mut d=vec![];let mut l=vec![];
 for &(a,_)in &h{let q=one(a);d.push(q.iter().map(|x|x.0).max().unwrap());l.push((16-q.iter().map(|x|x.1).max().unwrap()).max(0))}
 Data{deck,h,i,d,l,den:comb(n.iter().sum::<u8>()-5,5)}
}
// Invert multiplicity requirements. A hand is present in several posting lists.
fn reverse(a:&Data)->Vec<Menu>{
 let n=a.h.len();let words=n.div_ceil(64);
 let mut index=vec![vec![!0u64;words];16*4];
 for (j,(h,_))in a.h.iter().enumerate(){
    for i in 0..16{for k in h[i]as usize+1..4{index[i*4+k][j/64]&=!(1<<(j%64))}}
 }
 let mut out=vec![vec![];n];
 for m in 0..=3{
   let mut needs=vec![];enumerate(&a.deck,m,0,[0;16],1,&mut needs);
   for(t,_)in needs{
     if let Some(op)=option(t){
       let mut v=vec![!0u64;words];if n%64!=0{v[words-1]=(1u64<<(n%64))-1}
       for i in 0..16{if t[i]>0{
         for (z,mask) in v.iter_mut().zip(&index[4*i+t[i]as usize]){*z&=mask}
       }}
       for(w,mut bits)in v.into_iter().enumerate(){
         while bits!=0{let j=w*64+bits.trailing_zeros()as usize;out[j].push(op);bits&=bits-1}
       }
     }
   }
 }
 for q in &mut out{finish(q)}out
}
type Row=Vec<(usize,i64)>;
fn weights(a:&Data,i:usize)->Row{
 let mut t=a.deck;for(j,k) in t.iter_mut().enumerate(){*k-=a.h[i].0[j]}
 let mut v=vec![];enumerate(&t,5,0,[0;16],1,&mut v);
 v.into_iter().map(|(h,w)|(a.i[&h],w)).collect()
}
fn scan(a:&Data,i:usize)->Row{
 let mut t=a.deck;for(j,k) in t.iter_mut().enumerate(){*k-=a.h[i].0[j]}
 let mut v=vec![];
 for (j,(u,_))in a.h.iter().enumerate(){
   let mut w=1;
   for x in 0..16{if u[x]!=0{w*=comb(t[x],u[x]);if w==0{break}}}
   if w!=0{v.push((j,w))}
 }v
}
fn prefix(v:&mut VecHP){for x in 1..62{v[x]+=v[x-1]}}
fn hp(a:&Data,v:&Row)->VecHP{
 let mut q=[0;62];
 for &(j,k)in v{q[a.d[j]+1]+=k*a.l[j]}
 prefix(&mut q);q
}
fn single(a:&Data,v:&Row,x:usize)->i64{v.iter().map(|&(j,k)|if a.d[j]<x{k*a.l[j]}else{0}).sum()}
struct Sup{table:Vec<VecHP>,rows:Vec<Row>,mass:Vec<i64>}
fn build(a:&Data)->Sup{
 let mut map=HashMap::new();let mut table=vec![];let mut mass=vec![];let mut rows=vec![];
 for (j,&(h,_)) in a.h.iter().enumerate(){
   let mut sets=vec![];subsets(h,0,[0;16],&mut sets);
   let mut row=vec![];
   for t in sets{
     let s=*map.entry(t).or_insert_with(||{table.push([0;62]);mass.push(0);table.len()-1});
     let(mut w,mut k)=(1,1);
     for m in 0..16{if h[m]!=0{
        w*=comb(a.deck[m]-t[m],h[m]-t[m]);
        k*=comb(h[m],t[m])*if t[m]%2==0{1}else{-1};
     }}
     table[s][a.d[j]+1]+=w*a.l[j];mass[s]+=w;
     row.push((s,k));
   }
   rows.push(row);
 }
 Sup{table,mass,rows}
}
fn exclusion(q:&Sup,i:usize)->(VecHP,i64){
 let mut v=[0;62];let mut n=0;
 for &(j,c)in &q.rows[i]{
    n+=q.mass[j]*c;
    for(k,x)in v.iter_mut().zip(q.table[j].iter()){*k+=x*c}
 }
 prefix(&mut v);(v,n)
}
fn certify(a:&Data,emit:bool,folder:&str){
 let q=build(a);let menus=reverse(a);
 let mut total=[0i64;61];let mut pairs=0;
 let mut log=String::new();
 for(i,&(h,f))in a.h.iter().enumerate(){
    let allow=one(h);assert_eq!(allow,menus[i]);
    let row=weights(a,i);assert_eq!(row,scan(a,i));pairs+=row.len();
    let(v,mass)=exclusion(&q,i);
    assert_eq!(mass,a.den);assert_eq!(mass,row.iter().map(|x|x.1).sum::<i64>());
    assert_eq!(v,hp(a,&row));
    for x in 0..=60{
       assert_eq!(single(a,&row,x),v[x]);
       let cost=|(d,g):(usize,i64)|if d>=x{0}else{(12-g).max(0)*mass+v[x-d]};
       let best=allow.iter().copied().map(cost).min().unwrap();
       total[x]+=f*best;
       if emit{
           let mut opts=allow.iter().copied().filter(|p|cost(*p)==best).map(|(d,g)|(d,(12-g).max(0))).collect::<Vec<_>>();
           opts.sort();opts.dedup();
           let list=opts.iter().map(|(d,l)|format!("{d}/{l}")).collect::<Vec<_>>().join("|");
           log.push_str(&format!("{} {x} {f} {mass} {best} {} {list}
",h[..7].iter().map(|v|v.to_string()).collect::<String>(),v[x]));
       }
    }
 }
 if emit{
   let mut f=std::fs::File::create_new(format!("{folder}/answers.txt")).unwrap();f.write_all(log.as_bytes()).unwrap();
   assert_eq!((total[36],total[30],pairs,q.table.len()),(291841928,175628182,53552,639));
 }
 println!("case {} {} {} {} {}",a.h.len(),pairs,q.table.len(),q.rows.iter().map(|v|v.len()).sum::<usize>(),a.den)
}
#[link(name="kernel32")]extern "system"{
 fn GetCurrentThread()->isize;
 fn GetThreadTimes(h:isize,ct:*mut u64,et:*mut u64,kt:*mut u64,ut:*mut u64)->i32;
}
fn cpu()->u64{unsafe{let(mut c,mut e,mut k,mut u)=(0,0,0,0);assert_ne!(0,GetThreadTimes(GetCurrentThread(),&mut c,&mut e,&mut k,&mut u));100*(k+u)}}
fn bench<T>(name:&str,op:&str,q:usize,f:impl Fn()->T){
 // Replications are timed in blocks. Consume each result, including row storage and destruction.
 let mut reps=1;
 loop{
    let t=Instant::now();for _ in 0..reps{drop(opaque(f()))}
    if t.elapsed().as_micros()>=400||reps>=65536{break}reps*=2;
 }
 let c=cpu();let t=Instant::now();let mut v=vec![];
 for _ in 0..21{
    let at=Instant::now();for _ in 0..reps{drop(opaque(f()))}
    v.push(at.elapsed().as_nanos()as u64/reps);
 }
 let tot=t.elapsed().as_nanos();let c=cpu()-c;
 v.sort();
 println!("timing {name} {op} {q} {reps} {} {} {} {tot} {c}",v[10],v[19],v[20])
}
fn main(){
 let folder=std::env::args().nth(1).unwrap();
 for(name,cards)in [("toy",vec![5,3,2,4,2,2,2]),("base",vec![5,4,1,1]),("mixed",vec![5,4,1,1,1,1,1]),("u12",vec![1;12]),("u14",vec![1;14])]{
   let a=&data(&cards);let n=a.h.len();
   certify(a,name=="toy",&folder);
   let rows:Vec<_>=(0..n).map(|i|weights(a,i)).collect();
   let sup=build(a);
   bench(name,"forward",n,||(0..n).map(|i|one(a.h[i].0)).collect::<Vec<_>>());
   bench(name,"inverse",n,||reverse(a));
   bench(name,"sparse_build",n,||(0..n).map(|i|weights(a,i)).collect::<Vec<_>>());
   bench(name,"ex_build",n,||build(a));
   for k in [1,4,16,61]{
      let v=&rows[n/2];
      bench(name,"scalar",k,|| (0..k).map(|i|single(a,opaque(v),opaque(1+i*7%26))).sum::<i64>());
      bench(name,"hp",k,||{let z=hp(a,opaque(v));(0..k).map(|i|z[opaque(1+i*7%26)]).sum::<i64>()});
   }
   let mut qs=vec![1,4,16,n/3,n];qs.sort();qs.dedup();
   for q in qs{
      let at=|j|j*n/q;
      bench(name,"sparse_hot",q,||(0..q).map(|j|hp(a,&rows[at(j)])).collect::<Vec<_>>());
      bench(name,"sparse_cold",q,||(0..q).map(|j|hp(a,&weights(a,at(j)))).collect::<Vec<_>>());
      bench(name,"scan_cold",q,||(0..q).map(|j|hp(a,&scan(a,at(j)))).collect::<Vec<_>>());
      bench(name,"ex_hot",q,||(0..q).map(|j|exclusion(&sup,at(j))).collect::<Vec<_>>());
      bench(name,"ex_cold",q,||{let s=build(a);(0..q).map(|j|exclusion(&s,at(j))).collect::<Vec<_>>()});
   }
 }
}
