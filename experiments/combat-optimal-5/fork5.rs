// Independent of the draw operator. Resolve the complete random event before
// returning control. Death ends a branch, including midway through an attack.
const FORK:usize=52;
const SURPRISE:u8=44;
const NEST:usize=28;
const TAKEN:usize=29;
const WALLET:usize=30;
// Both spawns use the same pre-spawn set of live HP exclusions (empty).
// The newly spawned carrier does not remove a value from the second roll.
fn surprise(g:&Game,mut m:Move,reverse:bool)->(u64,Mass){
    m.state.x[FORK]=0;
    m.draw=m.state.x[NEST];m.state.x[NEST]=0;
    m.state.x[PH]=3;m.state.x[BOOST]=0;
    let (d,rows)=branches(g,m,reverse);
    let mut all=Vec::with_capacity(rows.len()*25);
    for (s,n) in rows{
        for j in 0..25{
            let mut t=s;
            t.x[1]=11+if reverse{4-j%5}else{j/5};
            t.x[2]=14+if reverse{4-j/5}else{j%5};
            all.push((t,n))
        }
    }
    (d*25,all)
}
const HAVOC:u8=40;
const CINDER:u8=42;
const SWORD:u8=43;
type Mass=Vec<(State,u64)>;
fn merge(out:&mut Mass,s:State,w:u64){
    if let Some(x)=out.iter_mut().find(|z|z.0==s){x.1+=w}else{out.push((s,w))}
}
fn gcd64(mut a:u64,mut b:u64)->u64{while b>0{(a,b)=(b,a%b)}a}
fn conditional(parts:Vec<(u64,u64,Mass)>)->(u64,Mass){
    let common=parts.iter().fold(1,|d,(_,r,_)|d/gcd64(d,*r)*r);
    let mut sum=0;let mut v=vec![];
    for (w,d,row) in parts{
        sum+=w;
        for (s,n) in row{merge(&mut v,s,n*w*(common/d))}
    }
    assert!(sum>0);
    (common*sum,v)
}
fn items(b:Bag,physical:bool)->Vec<(usize,u64)>{
    let mut v=Vec::new();
    for j in 0..TYPES{
        if count(b,j)==0{continue}
        if physical{for _ in 0..count(b,j){v.push((j,1))}}
        else{v.push((j,count(b,j)as u64))}
    }
    if physical{v.reverse()}
    v
}
fn forced(g:&Game,mut s:State,k:usize,hand:usize,target:u8,verify:bool)->(u64,Mass){
    // One copy of Havoc. Legal pool excludes another automatic effect,
    // loss of HP, counterattacks, permanent powers, and pending choices.
    let c=g.cards[k];assert!(matches!(c.kind,0..=3|4|5|6|7|11|12|13|23|26|27|29|38|39|41|47));
    take(&mut s.b,k);
    if s.x[TOP]!=0{assert_eq!(s.x[TOP]as usize,k+1);pop_top(&mut s)}
    let mut z=if ethereal(c){Move::new(s)}else{
        assert_eq!(s.x[CHEAP],0);
        add(&mut s.h,k);s.x[CHEAP]=k as u8+1;
        let mut a=play(g,s,88+target);
        assert!(a.cost==0&&a.state.x[CHOICE]==0&&a.state.x[FORK]==0);
        if !a.state.won() && a.draw==0 && !matches!(c.kind,29|41){take(&mut a.state.r,k)}
        a
    };
    z.state.x[USED]=1;
    z.after=TYPES;
    let (den,mut v)=branches(g,z,verify);
    for (b,_) in &mut v{add(&mut b.r,hand)}
    (den,v)
}
fn toss(mut s:State,c:Card,i:u8,reverse:bool)->(u64,Mass){
    let hits=3+c.up;
    let amount=c.hit as u16+s.x[STR]as u16+s.x[VIGOR]as u16;
    let mul=if i==103&&s.x[PH]!=0{70}else if s.x[PW]>0{75}else{100};
    s.x[VIGOR]=0;
    let width=if s.x[61]!=0{4}else{3};
    let unit=if width==4{12}else{6};
    let mut v=vec![(s,1)];
    for _ in 0..hits{
        let mut next=vec![];
        for (y,n) in v{
            let count=(0..width).filter(|&j|y.x[loc(HP,j)]!=0).count()as u64;
            if count==0{merge(&mut next,y,n*unit);continue}
            for a in 0..width{
                let j=if reverse{width-1-a}else{a};
                if y.x[loc(HP,j)]==0{continue}
                let mut q=y;
                let factor=if y.x[loc(VUL,j)]>0{6+y.x[PAPER_PHROG]+y.x[CRUEL]}else{4};
                q.hit(j,(amount as u32*factor as u32*mul as u32/400).min(255)as u8);
                if i==105&&spines(q.x[PH],j){
                    q.x[REFLECTED]+=2u8.saturating_sub(q.x[D]);q.x[D]=q.x[D].saturating_sub(2)
                }
                if i==111&&q.x[0]==0{q.hit(1,255)}
                merge(&mut next,q,n*(unit/count))
            }
        }
        v=next
    }
    (unit.pow(hits as u32),v)
}
fn special(g:&Game,m:Move,verify:bool)->(u64,Mass){
    let mut s=m.state;let id=s.x[FORK];s.x[FORK]=0;
    let k=m.after;
    let (d,v)=match id{
        CASCADE=>collect_chain(g,s,&mut vec![],k,verify),
        TRUE_GRIT=>random_grit(g,s,k,verify),
        PILLAGE_FORK=>chain_draw(g,s,k,verify),
        THRASH_FORK=>random_fold(g,s,k,verify),
        BROOD=>spawn_mass(g,m,verify),
        SURPRISE=>surprise(g,m,verify),
        ON_KILL=>on_kill(g,s,k,verify),
        TWO_BURNS=>dual_exhaust(s,k,verify),
        POST_PLAY=>post_play(g,s,verify),
        HAVOC=>{
            if s.b==0{s.b=s.r;s.r=0}
            if s.b==0{add(&mut s.r,k);(1,vec![(s,1)])}
            else{
                assert!(s.x[2]==0&&s.x[57]==0);
                let input=if s.x[TOP]>0{one(s.x[TOP]as usize-1)}else{s.b};
                let mut parts=vec![];
                for (j,w) in items(input,verify){
                    let targets=if g.cards[j].target==1{(0..2u8).filter(|&t|s.x[t as usize]>0).collect()}else{vec![0]};
                    let branches=targets.into_iter().map(|t|{
                        let (d,r)=forced(g,s,j,k,t,verify);
                        (1,d,r)
                    }).collect();
                    let (den,row)=conditional(branches);
                    parts.push((w,den,row))
                }
                conditional(parts)
            }
        },
        CINDER=>{
            assert_eq!(s.x[CHEAP],0);
            let mut rows=vec![];
            add(&mut s.r,k);s.x[USED]=1;
            if s.x[ASH]>0{s.x[ASH]+=1}
            for (j,w) in items(s.h,verify){
                let mut y=s;take(&mut y.h,j);merge(&mut rows,y,w)
            }
            (size(s.h)as u64,rows)
        },
        SWORD=>{
            add(&mut s.r,k);
            assert!(!matches!(g.enemy,107|110));
            let mut c=g.cards[k];
            if s.x[PRE_SWORD]!=0{c.up=s.x[PRE_SWORD]-1}
            s.x[PRE_SWORD]=0;
            toss(s,c,g.enemy,verify)
        },
        _=>unreachable!()
    };
    assert!(d>0&&v.iter().map(|x|x.1).sum::<u64>()==d);
    (d,v)
}
