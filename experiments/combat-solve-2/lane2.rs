// Multi-enemy extension. Masked fields are copied unchanged unless written
// below. In particular 57..61 are lane four, 28..30 and 63 enemy phases.
#[inline]
fn simple2(g:&Game,s:&State)->bool{
    if !matches!(g.enemy,105..=107){return simple(g,s)}
    if g.razor{return false}
    const MASK:[u8;KEYS]={
        let mut m=policy_mask();m[28]=0;m[29]=0;m[30]=0;
        m[57]=0;m[58]=0;m[59]=0;m[60]=0;m[61]=0;m[63]=0;
        m[STUN]=0;m
    };
    let mut veto=0;
    for i in 20..KEYS{veto|=s.x[i]&MASK[i]}
    veto==0
}
#[inline]
fn active(g:&Game,s:&State,ok:bool,a:u8)->bool{
    if (1..=64).contains(&a) && a%4==0{return false}
    if !usable(g,ok,a){return false}
    let c=g.cards[((a-1)/4)as usize];
    if g.enemy==105 && c.hit!=0 && spines(s.x[PH],((a-1)%4)as usize){return false}
    true
}
#[inline]
fn hot(g:&Game,s:State,a:u8)->Move{
    let j=((a-1)%4)as usize;
    if j==3{
        // Fourth target has a separate storage lane. Generic until rewritten.
        return play(g,s,a)
    }
    let mut m=short(g,s,a);
    if g.enemy==107 && s.x[j]!=0 && m.state.x[j]==0 && !m.state.won(){
        m.state.x[STUN]=1;m.state.x[BOOST]+=5
    }
    m
}
