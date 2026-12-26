// The defeated host remains in native slot zero. Replace that slot in
// the mathematical state: the four live spawn slots now use lanes 0..3.
const PHROG:u8=128;
const INFECTION:u8=66;
const BROOD:u8=75;
fn worm_attack(s:State,j:usize)->(u8,u8){
    let t=s.x[PH];
    if t==1{return (5,4)}
    if t<3{return (0,0)}
    let elapsed=t-3+(j%2)as u8;
    if elapsed%2==0{(7+elapsed,1)}else{(0,0)}
}
fn next_brood(g:&Game,s:&mut State,m:u8){
    let k=(0..g.n).find(|&i|g.cards[i].kind==INFECTION).unwrap();
    if m==0{for _ in 0..3{add(&mut s.r,k)}}
    if m>=3{
        for j in 0..4{if s.x[loc(HP,j)]>0&&(m-3+(j%2)as u8)%2==1{add(&mut s.r,k)}}
    }
    s.x[PH]=if m==1{0}else{m+1}
}
fn spawn_mass(g:&Game,mut m:Move,audit:bool)->(u64,Mass){
    m.state.x[FORK]=0;
    m.draw=m.state.x[NEST];m.state.x[NEST]=0;m.state.x[PH]=2;
    let (den,rows)=branches(g,m,audit);
    let mut all=Vec::with_capacity(rows.len()*120);
    for (s,w) in rows{
        if audit{
            // Permutation reader by mixed radix selection without replacement.
            for rank in 0..120{
                let mut x=rank;
                let mut choices=vec![22,21,20,19,18];
                let mut z=s;
                for i in 0..4{
                    let d=choices.len();
                    z.x[loc(HP,i)]=choices.remove(x%d);x/=d
                }
                all.push((z,w))
            }
        }else{
            for a in 18..=22{for b in 18..=22{
                if a==b{continue}
                for c in 18..=22{if c!=a&&c!=b{
                    for d in 18..=22{if d!=a&&d!=b&&d!=c{
                        let mut z=s;
                        z.x[..3].copy_from_slice(&[a,b,c]);z.x[57]=d;
                        all.push((z,w))
                    }}
                }}
            }}
        }
    }
    if m.state.x[29]>0||m.state.x[30]>0{
        let mut joined=Vec::with_capacity(all.len());
        for (mut y,w) in all{
            for j in 0..4{
                y.hit(j,y.x[29]);
                if y.x[loc(HP,j)]>0{y.x[loc(VUL,j)]=y.x[30]}
            }
            y.x[29]=0;y.x[30]=0;
            merge(&mut joined,y,w)
        }
        return (den*120,joined)
    }
    (den*120,all)
}
