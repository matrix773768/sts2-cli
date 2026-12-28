// Estimate the cost of a *second* distribution, not a probability or
// a quote. The support of an ordinary unordered hand is the coefficient
// of z^draw in the product of (1+z+...+z^count) per printed type.
// Guaranteed tops, forks, forced aftermaths and generators can change
// this estimate. Exact play and the backup never use the estimate.
fn expected_rows(m:&Move)->u64{
    let s=&m.state;
    let n=pile_n(s.b);let r=m.draw;
    let (bag,q)=if r>n{(s.r,r-n)}else{(s.b,r)};
    let q=usize::from(q.min(10).min(pile_n(bag)));
    let mut dp=[0u64;11];dp[0]=1;
    for h in bag.to_le_bytes(){
        if h==0{continue}
        for i in (1..=q).rev(){
            for k in 1..=i.min(usize::from(h)){dp[i]+=dp[i-k]}
        }
    }
    dp[q]*u64::from(m.intents.count_ones().max(1))
}
#[test]
fn bags_dont_count_physical_subsets(){
    let mut m=Move{state:State{h:0,b:0,r:0,x:[0;384]},draw:2,cost:0,intents:0,after:16,turn:false,incoming:0};
    m.state.b=2+256+65536;
    assert_eq!(expected_rows(&m),4);
    m.draw=3;
    assert_eq!(expected_rows(&m),3);
    m.state.r=2+256;
    m.draw=6;
    assert_eq!(expected_rows(&m),2)
}
