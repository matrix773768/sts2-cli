// Offline diagnosis only. Called after the whole policy has been evaluated.
// Recompute the full-information-after-draw Bellman value for each legal proposal.
fn price_menu(b:&Bound,p:&mut Plan){
    println!("PRICE");io::stdout().flush().unwrap();
    for line in io::stdin().lock().lines(){
        let text=line.unwrap();if text=="quit"{return}
        let mut args=text.split_whitespace();
        let turn:usize=num(&mut args);
        let s=read_state(&mut args);
        assert!((1..p.den.len()).contains(&turn));
        let r=Hand{h:encode(s.h),b:encode(s.b),n:1};
        let st=info(s);let (h,hp)=(s.x[120],s.x[0]);
        assert!(if turn==1{s==b.s}else{s==actual(b,st,h,hp,&r)});
        let (_,best)=p.choice(turn-1,st,h,hp,&r);
        let mut values=vec![p.den[turn],best.w,best.r];
        while let Some(word)=args.next(){
            let (m,_)=finish(b,s,word.parse().unwrap(),true);
            let z=m.state;
            // State::won also stops on player death. Only a living hero wins.
            let v=if z.won() && z.x[120]!=0{
                assert!(!m.turn&&z.x[120]==h);
                Score{w:p.den[turn],r:p.den[turn]*h as u128}
            }else if z.x[120]==0{assert!(z.won() && z.x[0]>0);Score::default()}else{
                assert!(m.draw==5 && z.h==0 && z.b==s.b && z.r==b.deck-z.b);
                p.val(turn,(info(z),r.b),z.x[120],z.x[0])
            };
            assert!(v<=best);
            values.push(v.w);values.push(v.r)
        }
        println!("LABEL {}",values.iter().map(u128::to_string).collect::<Vec<_>>().join(" "));
        io::stdout().flush().unwrap()
    }
}
