// W-series only. The ten base-cost-zero prints are selected independently.
// Hand and overflow receive successive parts of the draw. Permutations can
// be coalesced only WITHIN a destination in this order-insensitive domain.
const ZERO_POOL:[u8;10]=[14,18,10,80,38,82,72,95,28,50];
fn jackpot(g:&Game,m:Move,audit:bool)->(u64,Mass){
    let mut s=m.state;
    assert_eq!(s.x[FORK],253);
    assert_eq!(g.cards[m.after].kind,253);
    s.x[FORK]=0;
    let slots=ZERO_POOL.map(|id|g.cards[..g.n].iter().position(|c|c.kind==id&&c.up==0).expect("grant print"));
    dispose(&mut s,m.after);
    let room=(10-size(s.h)).min(3);
    let mut v=Vec::new();
    if audit{
        for i in 0..1000{
            let mut z=s;
            for (j,q) in [i/100,(i/10)%10,i%10].into_iter().enumerate(){
                if j<room as usize{add(&mut z.h,slots[q])}else{add(&mut z.r,slots[q])}
            }
            merge(&mut v,z,1);
        }
    }else{
        fn multisets(dst:&mut Vec<(Bag,u64)>,slots:&[usize],n:u8,mask:Bag,w:u64){
            if n==0{dst.push((mask,w));return}
            for q in 0..slots.len(){
                let k=slots[q];
                let own=count(mask,k)+1;
                let m=w*u64::from(size(mask)+1)/u64::from(own);
                multisets(dst,&slots[q..],n-1,mask+one(k),m);
            }
        }
        let mut hand=vec![];let mut trash=vec![];
        multisets(&mut hand,&slots,room,0,1);
        multisets(&mut trash,&slots,3-room,0,1);
        for (h,w) in hand{
            for &(r,u) in &trash{
                let mut z=s;z.h+=h;
                for &j in &slots{assert!(count(z.r,j)+count(r,j)<=31)}
                z.r+=r;
                v.push((z,w*u))
            }
        }
    }
    assert_eq!(v.iter().map(|x|x.1).sum::<u64>(),1000);
    (1000,v)
}
#[cfg(test)]
mod wide_tests{
    use super::*;
    fn fixture()->(Game,State){
        let mut g=Game{enemy:122,n:TYPES,..Game::default()};
        g.cards[0]=Card{kind:253,up:0,energy:3,hit:25,block:0,target:1};
        g.cards[1]=Card{kind:1,up:0,energy:1,hit:0,block:5,target:0};
        for (i,id) in ZERO_POOL.iter().enumerate(){
            let (hit,target)=match id{14=>(6,1),38=>(4,1),72=>(18,2),50=>(5,1),_=>(0,0)};
            g.cards[15+i]=Card{kind:*id,up:0,energy:0,hit,block:0,target};
        }
        let mut s=State::default();s.x[0]=150;s.x[E]=3;s.x[MAX_LIFE]=80;s.x[120]=70;s.x[ASH]=1;
        s.h=1;(g,s)
    }
    #[test]
    fn wide_split(){
        let (g,mut s)=fixture();
        for n in 0..10{
            s.x[NO_DRAW]=n%2;s.h=one(0)+one(1)*(n as u128);
            let m=play(&g,s,1);assert_eq!(m.state.x[0],125);
            let (d,p)=branches(&g,m,false);let (e,q)=branches(&g,m,true);
            assert_eq!((d,e),(1000,1000));
            assert_eq!(p.len(),if (8..=9).contains(&n){550}else{220});
            assert_eq!(p.len(),q.len());
            for (z,u) in p{
                assert_eq!((count(z.r,0),size(z.h),size(z.r)),(1,(n+3).min(10),1+(n+3).saturating_sub(10)));
                assert!(q.contains(&(z,u)))
            }
        }
    }
    #[test]
    fn wide_slots_and_selection(){
        let (g,mut s)=fixture();s.h=one(18)+one(20)+one(24);
        let mut a=[0;96];let mut b=[0;96];
        let n=legal(&g,s,&mut a);let j=auditor_menu(&g,s,&mut b);
        a[..n].sort();b[..j].sort();assert_eq!(a[..n],b[..j]);
        assert_eq!(&a[..n],&[0,137,145,161]);
        let m=play(&g,s,137);
        assert_eq!(m.state.x[CHOICE],CHOOSE_FUEL);
        let n=legal(&g,m.state,&mut a);let j=auditor_menu(&g,m.state,&mut b);
        a[..n].sort();b[..j].sort();assert_eq!(a[..n],b[..j]);
        assert_eq!(&a[..n],&[169,173]);
        let r=play(&g,m.state,173).state;
        assert_eq!((r.x[CHOICE],r.h,r.x[STR]),(0,one(20),1));
        s.b=one(24)+one(0)*2+one(21)+one(3)+one(16);
        let mut m=Move::new(s);m.draw=3;
        let (a,l)=branches(&g,m,false);
        let (b,r)=branches(&g,m,true);
        assert_eq!((a,b),(20,20));
        assert_eq!(l.len(),r.len());
        assert!(l.iter().all(|pair|r.contains(pair)));
    }
    #[test]
    #[should_panic]
    fn wide_counter_fails_closed(){
        let mut b=31*one(24);add(&mut b,24);
    }
}
