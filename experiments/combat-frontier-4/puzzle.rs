// This source is linked by puzzle4.py to the actual native bundle code.
use std::{io::{self,BufRead},collections::BTreeMap};
use window::{Pool,answer,settle,Quote};
type Counts=[usize;4]; // S D K(Impervious) B
fn choose(n:usize,k:usize)->usize{
    if k>n{return 0}
    (1..=k).fold(1,|a,i|a*(n+1-i)/i)
}
fn split(x:Counts,n:usize)->Vec<(Counts,Counts,f64)>{
    let mut out=vec![];
    let total=choose(x.iter().sum(),n);
    for i in 0..=x[0].min(n){for j in 0..=x[1].min(n-i){
        let k=n-i-j;if k>x[2]{continue}
        let p=(choose(x[0],i)*choose(x[1],j)*choose(x[2],k))as f64/total as f64;
        out.push(([i,j,k,0],[x[0]-i,x[1]-j,x[2]-k,0],p))
    }}
    assert!((out.iter().map(|t|t.2).sum::<f64>()-1.).abs()<1e-12);
    out
}
fn menu(cache:&mut BTreeMap<Counts,Vec<Mix>>,c:Counts,cold:bool)->Vec<Mix>{
    if !cold{if let Some(out)=cache.get(&c){return out.clone()}}
    let cards=[(6,0,1,0),(0,5,1,0),(0,30,2,0),(8,0,2,2)];
    let mut pool=Pool{top:vec![],unknown:vec![],bottom:vec![],discard:vec![]};
    for (i,(hit,guard,fee,vuln)) in cards.into_iter().enumerate(){
        pool.top.extend(std::iter::repeat_n(Unit{hit,guard,fee,vuln,exit:i==2,..Default::default()},c[i]))
    }
    let hand=pool.deal(5,0);assert_eq!(hand.len(),5);
    let out=bundles(&hand,3,0,0,false,false);
    if !cold{cache.insert(c,out.clone());}
    out
}
fn main(){
    let mut cache=BTreeMap::new();
    for line in io::stdin().lock().lines(){
        let fields:Vec<i32>=line.unwrap().split_whitespace().map(|x|x.parse().unwrap()).collect();
        let [s,d,k,pin,hp,v,x,y]=fields[..]else{panic!()};
        let deck=[s as usize,d as usize,k as usize,0];
        let mut sums=[0.;10];
        for (mut hand,rest,p)in split(deck,5-usize::from(pin>=0)){
            if pin>=0{hand[pin as usize]+=1}
            let open=menu(&mut cache,hand,false);
            let mut later=vec![];
            for (z,_,q)in split(rest,5){later.push((menu(&mut cache,z,false),q))}
            let calc=|m:&Mix,mode:usize|->Quote{
                let (hp2,carry)=settle(hp,0,v,m.single,if mode==1{0}else{m.vuln});
                let now=if hp2>0{(x-m.guard).max(0)}else{0};
                let mut out=Quote::default();
                if mode==2{
                    let rough=if hp2==0{0.}else{remaining(&mut vec![(hp2,y as f64)],0)};
                    out.sample(1.,now as f64+rough,now as f64,now==0,5);return out
                }
                for (choices,q)in &later{
                    let (_,bill)=answer(choices,|b|{
                        let (alive,_)=settle(hp2,0,carry,b.single,0);
                        let fee=if alive>0{(y-b.guard).max(0)}else{0};
                        Quote{loss:fee as f64,..Default::default()}
                    });
                    let paid=now as f64+bill.loss;
                    out.sample(*q,paid,paid,paid==0.,5-m.out.count_ones()as usize)
                }
                out
            };
            for mode in 0..4{
                let rebuild=menu(&mut cache,hand,mode==3);assert_eq!(rebuild,open);
                let (i,q)=answer(&rebuild,|m|calc(m,mode));
                let paid=calc(&open[i],0);
                sums[2*mode]+=p*q.loss;sums[2*mode+1]+=p*paid.loss;
                if mode==0{sums[8]+=p*paid.fail;sums[9]+=p*paid.stock}
            }
        }
        assert_eq!(&sums[..2],&sums[6..8]);
        println!("{:?}",sums);
    }
}
