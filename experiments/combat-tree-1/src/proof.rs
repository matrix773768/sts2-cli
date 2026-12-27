// Audit only. Independent old menu and physical slot transition weights.
// Output the exact rational support. Python reconstructs every weighted sum.
fn follow_law(g:&Game,p:&mut Propose,f:Front,num0:u128,den0:u128,fee:u64,step:usize){
    assert!(step<48);
    let (den,rows)=branches(g,f.m,true);
    assert_eq!(rows.iter().map(|row|row.1).sum::<u64>(),den);
    let mut combine:HashMap<State,u64>=HashMap::default();
    for (s,w) in rows{*combine.entry(s).or_default()+=w;}
    for (s,w) in combine{
        if w==0{continue}
        let n=num0*w as u128;let d=den0*den as u128;
        if !s.won(){
            let m=inventory(p,s,2,180).unwrap();
            if m.len()==1||forced_only(&s){
                let v=m[0];verify_word(g,s,v);
                follow_law(g,p,v,n,d,fee+u64::from(v.spent),step+1);continue
            }
        }
        println!("O {} {n} {d} {fee} {} {}",code10(s),s.won() as u8,write_state(s));
    }
}
fn prove(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let s=read_state(x);let root=num::<u8>(x)==1;
    let mask:u32=num(x);
    let mut p=Propose::new(g,initial);
    let menu=inventory(&mut p,s,if root{11}else{2},180).unwrap();
    checked(g,s,&menu);
    let free=menu.len()>1&&!forced_only(&s);
    println!("S {} {} {}",code10(s),menu.len(),free as u8);
    for (i,&f) in menu.iter().enumerate(){
        let cost=i64::from(f.spent)*1000+if free&&!f.m.state.won(){net.bill(g,f)}else{0};
        println!("Q {i} {} {} {} {} {} {} {cost}",f.path,f.len,f.spent,f.m.draw,f.m.turn as u8,f.m.state.won() as u8);
        if mask>>i&1!=0{println!("I {i}");follow_law(g,&mut p,f,1,1,0,0);}
    }
}
