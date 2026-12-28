// Consume already committed actions only. Announce the exact denominator
// before requesting any ticket. No search or evaluator is linked here.
use std::io::{self, BufRead, Write};
use combat_math_engine::*;
type Tokens<'a> = std::str::SplitWhitespace<'a>;
fn num<T: std::str::FromStr>(input: &mut Tokens) -> T {
    input.next().unwrap().parse().ok().unwrap()
}
fn main(){
    let mut lines=io::stdin().lock().lines();
    while let Some(text)=lines.next(){
        let line=text.unwrap();
        let mut x=line.split_whitespace();
        let g=load_game(&mut x);
        g.check_table(SCHEMA).unwrap();
        let s=read_state(&mut x);
        let path:Vec<u8>=x.map(|q|q.parse().unwrap()).collect();
        let (m,cost)=advance(&g,s,&path,true);
        let view=generation_view(&g,&m.state).unwrap();
        let here=view.as_ref().unwrap_or(&g);
        let (den,choices)=branches(here,m,false);
        assert!(den!=0 && den==choices.iter().map(|v|v.1).sum::<u64>());
        println!("{den} {cost} {} {} {}",m.draw,m.turn as u8,choices.len());
        io::stdout().flush().unwrap();
        let text=lines.next().unwrap().unwrap();
        let mut y=text.split_whitespace();
        let cmd=y.next().unwrap();
        if cmd=="member"{
            let z=read_state(&mut y);
            let n:u64=choices.iter().filter(|v|v.0==z).map(|v|v.1).sum();
            println!("{n}");
        }else{
            assert_eq!(cmd,"ticket");
            let mut ticket:u64=num(&mut y);
            assert!(ticket<den);
            let mut next=None;
            for &(q,v) in &choices{
                if ticket<v{next=Some(q);break}
                ticket-=v
            }
            let q=next.unwrap();
            let n:u64=choices.iter().filter(|v|v.0==q).map(|v|v.1).sum();
            let won=q.won()&&q.x[120]!=0;
            println!("{n} {} {}",won as u8,write_state(q));
        }
        io::stdout().flush().unwrap();
        assert!(y.next().is_none());
    }
}
