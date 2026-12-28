// Independent solver. No imports from the battle engine, no engine state input.
// The sole opening is the public list printed in MATRON.md. Sleep counter
// below zero, then absolute time after wake. No physical suit information.
use std::collections::HashMap;
use std::time::Instant;
type Bag=[u8;8]; // Strike, Defend, Bash, twin, Rampage, Stomp, Taunt, Sharp twin
const FULL:Bag=[5,4,1,2,1,1,1,1];
const START:Bag=[1,1,0,1,0,0,0,1]; // fifth card is AscendersBane
const FIRST:Bag=[9;8];
fn minus(x:Bag,y:Bag)->Bag{std::array::from_fn(|i|x[i]-y[i])}
fn plus(x:Bag,y:Bag)->Bag{std::array::from_fn(|i|x[i]+y[i])}
fn size(x:Bag)->u8{x.iter().sum()}
#[derive(Copy,Clone,Debug,PartialEq,Eq,Hash)]
struct Actor{age:i8,amplify:u8,bonus:u8,skill:u8}
const INIT:Actor=Actor{age:-3,amplify:0,bonus:0,skill:7};
type Position=(Actor,Bag);
#[derive(Clone,Copy,Debug)]
struct Deal{h:Bag,b:Bag,w:u32}
fn deals(k:Bag)->Vec<Deal>{
    if k==FIRST{return vec![Deal{h:START,b:minus(FULL,START),w:1}]}
    let (locked,bag)=if size(k)>=5{([0;8],k)}else{(k,minus(FULL,k))};
    let want=5-size(locked);
    let mut opts=HashMap::new();
    // Enumerate (labelled) subsets before merging. This reader never calls
    // the main binary or its choose/group routines.
    let mut physical=vec![];
    for i in 0..8{for _ in 0..bag[i]{physical.push(i)}}
    for bits in 0..(1u32<<physical.len()){
        if bits.count_ones()!=want as u32{continue}
        let mut v=[0;8];
        for (j,&id)in physical.iter().enumerate(){if bits&(1<<j)!=0{v[id]+=1}}
        *opts.entry(v).or_insert(0u32)+=1;
    }
    opts.into_iter().map(|(v,w)|Deal{h:plus(locked,v),b:minus(bag,v),w}).collect()
}
#[derive(Clone,Copy,Debug,PartialEq,Eq,Hash)]
struct Result1{future:Actor,damage:u8,pay:u8}
fn menu(a:Actor,h:Bag)->Vec<Result1>{
    #[derive(Clone,Copy)]
    struct Tmp{deck:Bag,mana:u8,hits:u8,loss:u8,guard:u8,now:Actor}
    fn visit(v:Tmp,pool:&mut Vec<Result1>){
        let f=v.now;
        let age=f.age;
        let drain=2*(age.max(0)as u8/4);
        let shield=match age{-3|-2=>12,-1=>11,_ if age%4==3=>14,_=>0};
        let hit=match age{..=-1=>0,_=>[21+drain,20+2*drain,14+drain,0][age as usize%4]};
        let d=v.loss.saturating_sub(shield);
        let next=Actor{age:if age<0&&d>0{0}else{age+1},amplify:f.amplify.saturating_sub(1),..f};
        let pay=hit.saturating_sub(v.guard);
        // Only collapse equal results and identical successor+payment.
        if let Some(s)=pool.iter_mut().find(|s|s.future==next&&s.pay==pay){s.damage=s.damage.max(d)}
        else{pool.push(Result1{future:next,pay,damage:d})}
        for i in 0..8{
            if v.deck[i]==0{continue}
            let cost=match i{2=>2,5=>3u8.saturating_sub(v.hits),_=>1};
            if cost>v.mana{continue}
            let mut t=v;t.deck[i]-=1;t.mana-=cost;
            if i==1||i==6{
                t.guard+=(if i==1{5u8}else{6}).saturating_sub(drain);
                t.now.skill=(t.now.skill+1)%10;
                if t.now.skill==0{t.guard+=7}
                if i==6{t.now.amplify+=1}
            }else{
                let raw=[6,0,8,5,10+f.bonus,12,0,7][i];
                let damage=raw.saturating_sub(drain)*(if f.amplify==0{2}else{3})/2;
                t.loss+=damage*if i==3||i==7{2}else{1};
                if i==2{t.now.amplify+=2}
                if i==4{t.now.bonus+=5}
                t.hits+=1;
            }
            visit(t,pool)
        }
    }
    let mut pool=vec![];
    visit(Tmp{deck:h,mana:3,hits:0,guard:0,loss:0,now:a},&mut pool);
    pool
}
#[derive(Clone,Copy)]
struct Option1{dest:u32,damage:u8,pay:u8}
struct Row{weight:u32,actions:Vec<Option1>}
struct Entry{p:Position,life:u8,out:Vec<Row>,power:Vec<u8>}
impl Entry{
    fn at(p:Position,h:u8)->Self{Self{p,life:h,out:vec![],power:vec![]}}
}
fn make()->(Vec<Vec<Entry>>,Vec<u128>){
    let mut hands=HashMap::new();
    let mut all=Vec::new();
    let mut deck=HashMap::new();
    let mut current=vec![Entry::at((INIT,FIRST),60)];
    let mut scales=vec![];
    let at=Instant::now();
    while !current.is_empty(){
        assert!(all.len()<20);
        let mut base=0u32;
        let mut index=HashMap::new();
        let mut next=Vec::<Entry>::new();
        for entry in &mut current{
            let (a,b)=entry.p;let mut den=0;
            for &Deal{h,b:after,w}in deck.entry(b).or_insert_with(||deals(b)).iter(){
                den+=w;
                let results=hands.entry((a,h)).or_insert_with(||menu(a,h));
                let mut actions=Vec::with_capacity(results.len());
                for &v in results.iter(){
                    let dest=if v.pay>=entry.life{u32::MAX}else{
                        let p=(v.future,after);
                        let i=*index.entry(p).or_insert_with(||{
                            let i=next.len();next.push(Entry::at(p,0));i
                        });
                        next[i].life=next[i].life.max(entry.life-v.pay);i as u32
                    };
                    actions.push(Option1{dest,damage:v.damage,pay:v.pay});
                }
                entry.out.push(Row{weight:w,actions});
            }
            if base==0{base=den}
            assert!(base>0&&base==den)
        }
        scales.push(base as u128);
        println!("T {} {base} {} {} {} {}",all.len()+1,current.len(),next.iter().map(|v|v.life).max().unwrap_or(0),hands.len(),at.elapsed().as_millis());
        all.push(current);current=next;
    }
    // Bound the largest remaining damage separately for every available
    // health. No random number generator is used.
    scales.push(1);
    for t in (0..all.len()).rev(){
        scales[t]*=scales[t+1];
        let (pre,post)=all.split_at_mut(t+1);
        for state in &mut pre[t]{
            let mut power=vec![0;state.life as usize+1];
            for row in &state.out{for v in &row.actions{
                for h in 1..=v.pay.min(state.life){power[h as usize]=power[h as usize].max(v.damage)}
                if v.dest==u32::MAX{assert!(state.life<=v.pay);continue}
                let v2=&post[0][v.dest as usize].power;
                for h in v.pay+1..=state.life{
                    power[h as usize]=power[h as usize].max(v.damage.saturating_add(v2[(h-v.pay)as usize]));
                }
            }}
            state.power=power;
        }
    }
    (all,scales)
}
type Score=(u128,u128);
type Memo=HashMap<(u32,u8,u8),Score>;
fn rate(g:&[Vec<Entry>],d:&[u128],i:u32,h:u8,hp:u8,cache:&mut[Memo],cash:bool)->Score{
    let node=&g[0][i as usize];
    if node.power[h as usize]<hp{return (0,0)}
    if let Some(y)=cache[0].get(&(i,h,hp)){return *y}
    let mut total=(0u128,0u128);
    for row in &node.out{
        let mut best=(0,0);
        for a in &row.actions{
            let u=if a.damage>=hp{(d[1],d[1]*h as u128)}
                else if a.pay>=h{(0,0)}
                else{rate(&g[1..],&d[1..],a.dest,h-a.pay,hp-a.damage,&mut cache[1..],cash)};
            if if cash{(128*u.0+u.1,u)>(128*best.0+best.1,best)}else{u>best}{best=u}
        }
        total.0+=best.0*row.weight as u128;total.1+=best.1*row.weight as u128;
    }
    assert!(total.0>0 && total.0<=d[0] && total.1<=60*total.0);
    cache[0].insert((i,h,hp),total);total
}
fn main(){
    let at=Instant::now();let (b,d)=make();
    for cash in [false,true]{
        let mut memo=(0..b.len()).map(|_|Memo::new()).collect::<Vec<_>>();
        let y=rate(&b,&d,0,60,233,&mut memo,cash);
        println!("V {cash} {} {} {} {} {} {}",d[0],y.0,y.1,memo.iter().map(|v|v.len()).sum::<usize>(),at.elapsed().as_millis(),b[0][0].power[60]);
    }
}
