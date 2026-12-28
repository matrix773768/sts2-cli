// Preserve insertion order and test the complete state on every hit.
// No digest comparison can merge two legal but distinct outcomes.
fn bucket_index(s:&State)->usize{
    let mut h=0x83c2_73ab_9f71_4c61u64;
    for mask in [s.h,s.b,s.r]{
        h=(h^(mask as u64)).wrapping_mul(0x9e3779b97f4a7c15);
        h=(h^((mask>>64)as u64)).wrapping_mul(0xd6e8feb86659fd93)
    }
    for part in s.x.chunks_exact(8){
        h=(h^u64::from_le_bytes(part.try_into().unwrap())).wrapping_mul(0x9e3779b97f4a7c15);
        h=h.rotate_left(27)
    }
    h^=h>>31;h=h.wrapping_mul(0xbf58476d1ce4e5b9);(h^(h>>30))as usize
}
fn weighted_append(out:&mut Mass,index:&mut[usize],s:State,weight:u64){
    if index.is_empty(){merge(out,s,weight);return}
    let mut i=bucket_index(&s)&(index.len()-1);
    while index[i]!=0{
        let p=&mut out[index[i]-1];
        if p.0==s{p.1+=weight;return}
        i=(i+1)&(index.len()-1)
    }
    out.push((s,weight));index[i]=out.len();
}
#[test]
fn every_key_byte_stays_distinct(){
    let mut indexed=vec![];let mut simple=vec![];
    let mut index=vec![0;512];
    for i in 0..1300{
        let mut s=State::default();s.x[(347*i)%384]=2;s.h=(i%3)as u128;
        weighted_append(&mut indexed,&mut index,s,i as u64);
        merge(&mut simple,s,i as u64)
    }
    assert!(simple.len()==384 && indexed==simple);
}
#[test]
fn trinket_after_forced_potion(){
    let mut g=Game{enemy:120,n:1,..Game::default()};
    g.cards[0]=Card{kind:0,up:0,energy:1,hit:6,block:0,target:1};
    let mut s=State::default();s.x[0]=80;s.x[TRINKET]=1;s.x[POT]=43;s.b=1;
    let m=play(&g,s,82);
    assert_eq!((m.state.x[STR],m.state.x[DRINK_WAIT]),(0,1));
    let (_,v)=branches(&g,m,false);
    assert_eq!(v.len(),1);
    let u=&v[0].0;
    assert_eq!((u.x[STR],u.x[TRINKET_END],u.x[DRINK_WAIT],u.x[0]),(3,3,0,74))
}
