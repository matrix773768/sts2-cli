// One root only. No seed, native future, order, model, or policy is an input.
// Normalize two health lanes, caching every distinct *physical* legal hand.
// At a player turn the discard pile is determined by the hand and bag.
// Nothing draws mid-turn, creates a card or removes one except the opening curse.
use std::collections::HashMap;
use std::time::Instant;
type Id=u16;
type Facts=[u8;8];
type Key=(Facts,Id);
const L:[usize;8]=[3,6,12,13,25,73,173,380];
fn info(s:State)->Facts{L.map(|i|s.x[i])}
const N:[u8;9]=[5,4,1,1,2,1,1,1,1];
fn encode(b:u128)->Id {
    let mut t=0;
    for j in 0..9{let v=count(b,j);assert!(v<=N[j]);t=t*(N[j]+1)as Id+v as Id}
    assert_eq!(b>>72,0);t
}
fn unpack(mut k:Id)->u128{
    let mut b=0;
    for i in (0..9).rev(){
        let p=(N[i]+1)as Id;
        b+=one(i)*(k%p)as u128;k/=p;
    }
    assert_eq!(k,0);b
}
#[derive(Clone,Copy,Debug)]
struct Hand{h:Id,b:Id,n:u64}
#[derive(Clone,Debug)]
struct Law{den:u64,rows:Vec<Hand>}
#[derive(Clone,Copy,Debug)]
struct Edge{st:Facts,d:u8,c:u8,path:u64}
#[derive(Default)]
struct Cases{
    patterns:HashMap<Key,Vec<Edge>>,
    draws:HashMap<Id,Law>,
    tested:usize, moves:usize, dead_ends:usize,
}
struct Bound{g:Game,s:State,deck:u128}
impl Bound{
    fn bind(g:Game,s:State)->Self{
        assert_eq!(g.enemy,204);assert_eq!(g.n,9);
        assert_eq!(g.cards[..9].iter().map(|c|c.kind).collect::<Vec<_>>(),[0,1,2,3,12,17,27,32,12]);
        assert_eq!(s.h+s.b, (0..9).map(|j|one(j)*N[j]as u128).sum::<u128>());
        assert_eq!(s.x[0],233);assert_eq!(s.x[120],60);
        assert_eq!(info(s),[12,0,0,0,0,4,8,0]);
        assert_eq!(s.x[204],18);assert!(s.r==0 && count(s.h,3)==1);
        Self{g,s,deck:s.h+s.b-one(3)}
    }
    fn model(&self,q:Facts,hand:u128)->State{
        let mut v=self.s;
        for (i,k)in L.into_iter().enumerate(){v.x[k]=q[i]}
        v.h=hand;v.b=0;v.r=self.deck+one(3)*count(hand,3)as u128-hand;
        v
    }
    fn turn(&self,v:State,len:usize,path:u64,cache:&mut Cases,mut all:&mut Vec<Edge>){
        assert!(len<6 && v.x[0]>0 && v.x[120]==60);
        let mut a=[0;96];let mut b=[0;96];
        let n=legal(&self.g,v,&mut a);let m=auditor_menu(&self.g,v,&mut b);
        assert_eq!(m,n);
        a[..n].sort_unstable();b[..m].sort_unstable();assert_eq!(a[..n],b[..m]);
        for &act in &a[..n]{
            let t=play(&self.g,v,act);cache.moves+=1;
            let z=t.state;
            assert_eq!(z.x[FORK],0);assert_eq!(z.x[CHOICE],0);
            assert!(z.x[0]>0 && z.x[120]>0);
            let word=path|(((act as u64)+1)<<(8*len));
            if act!=0{
                assert!(t.draw==0 && t.cost==0 && !t.turn && z.x[0]<=v.x[0]);
                self.turn(z,len+1,word,cache,&mut all)
            }else{
                cache.tested+=1;
                assert!(t.turn && t.draw==5 && z.h==0 && z.b==0 && z.r==self.deck);
                assert_eq!(t.cost as u8,60-z.x[120]);
                let st=info(z);
                let mut x=self.model(st,0).x;
                x[0]=z.x[0];x[120]=z.x[120];
                assert!(x==z.x,"unexpected persistent lane {:?}",(0..x.len()).filter(|&i|x[i]!=z.x[i]).collect::<Vec<_>>());
                let (d,c)=(233-z.x[0],60-z.x[120]);
                // Equal future mechanics and no HP-triggered events here.
                if all.iter().any(|e|e.st==st&&e.d>=d&&e.c<=c){continue}
                all.retain(|e|!(e.st==st&&d>=e.d&&c<=e.c));
                all.push(Edge{st,d,c,path:word});
            }
        }
    }
    fn hand(&self,cache:&mut Cases,st:Facts,h:Id){
        if cache.patterns.contains_key(&(st,h)){return}
        let mut v=vec![];
        self.turn(self.model(st,unpack(h)),0,0,cache,&mut v);
        assert!(!v.is_empty());cache.patterns.insert((st,h),v);
    }
    fn chance(&self,store:&mut Cases,k:Id){
        if store.draws.contains_key(&k){return}
        let mut s=self.s;s.h=0;s.b=unpack(k);s.r=self.deck-s.b;
        let m=play(&self.g,s,0);
        assert!(m.turn&&m.draw==5&&m.state.r==s.r&&m.state.b==s.b);
        let (den,r)=branches(&self.g,m,false);
        let mut law=Law{den,rows:vec![]};let mut total=0;
        for (z,n)in r{
            assert!(n>0&&z.h+z.b+z.r==self.deck&&z.x==m.state.x);
            let h=encode(z.h);let b=encode(z.b);
            assert_eq!(unpack(h),z.h);assert_eq!(unpack(b),z.b);
            law.rows.push(Hand{h,b,n});total+=n;
        }
        assert_eq!(total,den);store.draws.insert(k,law);
    }
}
#[derive(Default)]
struct Band{points:Vec<(u8,u8)>}
impl Band{
    // Support only. Continue at 1 HP even past a kill for a safe superset.
    // Scores and probability masses are computed later without that relaxation.
    fn add(&mut self,hp:u8,enemy:u8){
        if self.points.iter().any(|&(h,p)|h>=hp&&p<=enemy){return}
        self.points.retain(|&(h,p)|h>hp||p<enemy);self.points.push((hp,enemy));
    }
}
type Layer=HashMap<Key,Band>;
const START:Id=6000;
fn scan(game:&Bound,n:usize)->(Vec<Layer>,Cases){
    let at=Instant::now();
    let mut store=Cases::default();
    let mut layers=vec![Layer::new()];
    layers[0].entry((info(game.s),START)).or_default().add(60,233);
    store.draws.insert(START,Law{den:1,rows:vec![Hand{h:encode(game.s.h),b:encode(game.s.b),n:1}]});
    for t in 1..=n{
        let mut next=Layer::new();let mut kill=0;let mut denom=0;
        let mut arcs=0;let mut hits=0;let mut worst=0;let mut nmin=233;
        let layer=layers.last().unwrap();
        for (&(st,b),band) in layer{
            game.chance(&mut store,b);
            let law=&store.draws[&b];
            if denom==0{denom=law.den}
            assert_eq!(denom,law.den);
            let rows=law.rows.clone();
            for row in rows{
                game.hand(&mut store,st,row.h);
                let acts=&store.patterns[&(st,row.h)];
                hits+=1;arcs+=acts.len();
                for e in acts{
                    let mut target=None;
                    for &(h,p) in &band.points{
                        if e.d>=p{kill=kill.max(h)}
                        if e.c>=h{store.dead_ends+=1;continue}
                        if target.is_none(){target=Some(next.entry((e.st,row.b)).or_default())}
                        target.as_deref_mut().unwrap().add(h-e.c,p.saturating_sub(e.d).max(1));
                        worst=worst.max(h-e.c);nmin=nmin.min(p.saturating_sub(e.d).max(1));
                    }
                }
            }
        }
        let rows=next.values().map(|v|v.points.len()).sum::<usize>();
        println!("T {t} {denom} {} {rows} {worst} {nmin} {kill} {hits} {arcs} {} {} {} {}",next.len(),store.patterns.len(),store.tested,store.moves,at.elapsed().as_millis());
        layers.push(next);
        if rows==0{break}
    }
    (layers,store)
}
fn main(){
    let line=std::io::stdin().lock().lines().next().unwrap().unwrap();
    let mut src=line.split_whitespace();let b=Bound::bind(load_game(&mut src),read_state(&mut src));
    assert!(src.next().is_none());
    let n:usize=std::env::args().nth(1).unwrap().parse().unwrap();
    let mode=std::env::args().nth(2).unwrap();
    let (layers,store)=scan(&b,n);
    if mode!="scan"{solve(&b,&layers,&store,&mode)}
}
