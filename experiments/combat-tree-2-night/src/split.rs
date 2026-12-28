// Atomic host death during a random volley. With one host every earlier
// target has probability one. Draw four distinct HP values before the next
// target and keep resolving the SAME attack. No player decision in between.
fn brood_shot(mut z:State,w:u64,rev:bool,next:&mut Mass) {
    assert_eq!(z.x[0],0);
    z.x[PH]=2;
    for k in 0..120 {
        let mut a=z;
        if rev {
            let mut ids=[18u8,19,20,21,22];
            let mut q=k;
            for i in 0..4 {
                let j=i+q%(5-i);
                ids.swap(i,j);
                a.x[loc(HP,i)]=ids[i];
                q/=5-i;
            }
        }else{
            let mut mask=31u32;
            let mut q=k;
            for i in 0..4 {
                let mut bits=mask;
                for _ in 0..q%(5-i){bits&=bits-1;}
                let j=bits.trailing_zeros();
                a.x[loc(HP,i)]=18+j as u8;
                mask^=1<<j;
                q/=5-i;
            }
        }
        next.push((a,w))
    }
}
