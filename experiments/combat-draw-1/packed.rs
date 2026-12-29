// Smaller forward comparator. A five-card hand has at most 26 subsets of size <=3.
fn forward(h:H)->Menu{
 let mut slots=[(0,0,0);32];let mut top=1;
 for (j,n)in h.into_iter().enumerate(){
    let (a,b,c)=[(1,6,0),(1,9,0),(2,15,0),(1,0,5),(1,0,8),(1,5,5),(1,0,0)][j%7];
    for _ in 0..n{
        for i in 0..top{
            let (e,d,g)=slots[i];if e+a<=3{slots[top]=(e+a,d+b,g+c);top+=1}
        }
    }
 }
 let mut z=slots[..top].iter().map(|&(_,d,g)|(d,g)).collect();finish(&mut z);z
}
fn pack(h:H)->u64{
    h.into_iter().rev().fold(0,|x,n|(x<<4)|n as u64)
}
const GUARD:u64=0x8888888888888888;
struct Query{bits:u64,d:usize,l:i64,idx:[(usize,u8);5],n:usize}
fn index(a:&Data)->Vec<Query>{
 a.h.iter().enumerate().map(|(j,&(h,_))|{
    let mut q=Query{bits:pack(h),d:a.d[j]+1,l:a.l[j],idx:[(0,0);5],n:0};
    for(i,k)in h.into_iter().enumerate(){if k!=0{q.idx[q.n]=(i,k);q.n+=1}}
    q
 }).collect()
}
fn fused(a:&Data,list:&[Query],r:usize,distinct:bool)->VecHP{
    let mut v=[0;62];let h=&list[r];
    if distinct{
        for j in list{if (j.bits&h.bits)==0{v[j.d]+=j.l}}
    }else{
        let mut table=[[1;6];16];
        for i in 0..16{
            let c=a.deck[i]-a.h[r].0[i];
            for k in 1..=a.deck[i] {table[i][k as usize]=comb(c,k);}
        }
        let rest=GUARD+pack(a.deck)-h.bits;
        for j in list{
           if (rest-j.bits)&GUARD==GUARD{
              let mut m=j.l;
              for &(i,k) in &j.idx[..j.n]{m*=table[i][k as usize]}
              v[j.d]+=m;
           }
        }
    }
    prefix(&mut v);v
}
fn main(){
 for(name,cards)in [("toy",vec![5,3,2,4,2,2,2]),("base",vec![5,4,1,1]),("mixed",vec![5,4,1,1,1,1,1]),("u12",vec![1;12]),("u14",vec![1;14])]{
    let a=&data(&cards);let n=a.h.len();let sets=cards.iter().all(|v|*v==1);
    let packed=index(a);let sup=build(a);
    let sparse:Vec<_>=(0..n).map(|i|weights(a,i)).collect();
    let all=||a.h.iter().map(|t|forward(t.0)).collect::<Vec<_>>();
    assert_eq!(reverse(a),all());
    for i in 0..n{
       assert_eq!(hp(a,&sparse[i]),fused(a,&packed,i,sets));
       assert_eq!(exclusion(&sup,i),(fused(a,&packed,i,sets),a.den));
    }
    bench(name,"slots",n,all);bench(name,"inverse",n,||reverse(a));
    let mut qs=vec![1,4,16,n/3,n];qs.sort();qs.dedup();
    for q in qs{
       let at=|j|j*n/q;
       bench(name,"fused",q,||{let l=index(a);(0..q).map(|j|fused(a,&l,at(j),sets)).collect::<Vec<_>>()});
       bench(name,"fused_hot",q,||(0..q).map(|j|fused(a,&packed,at(j),sets)).collect::<Vec<_>>());
       bench(name,"sparse",q,||(0..q).map(|j|hp(a,&weights(a,at(j)))).collect::<Vec<_>>());
       bench(name,"sparse_hot",q,||(0..q).map(|j|hp(a,&sparse[at(j)])).collect::<Vec<_>>());
       bench(name,"exclude",q,||{let e=build(a);(0..q).map(|j|exclusion(&e,at(j)).0).collect::<Vec<_>>()});
       bench(name,"exclude_hot",q,||(0..q).map(|j|exclusion(&sup,at(j)).0).collect::<Vec<_>>());
    }
 }
}
