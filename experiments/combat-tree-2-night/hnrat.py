"""Direct action map for slot 16..28 x active enemy lane five. No price bins."""
from build1 import replace as patch
def engine(files,local):
    y=files['menu.rs']
    y=patch(y,'102 + k as u8','fifth_id(k)',2)
    files['menu.rs']=y+'''
fn fifth_id(k:usize)->u8{
    assert!(k<29);
    if k<16{102+k as u8}else{216+k as u8}
}
#[test]
fn hello_fifth_roundtrip(){
    let mut g=Game::default();g.enemy=SWARM;g.n=29;
    let mut s=State::default();s.x[HP]=30;s.x[EXTRA_HP]=18;s.x[E]=2;
    for i in 16..29{
        let mut h=g.clone();
        h.cards[i]=Card{kind:0,energy:1,hit:6,target:1,..Card::default()};
        s.h=one(i);
        let m=play(&h,s,fifth_id(i));
        assert_eq!(m.state.x[EXTRA_HP],12);assert_eq!(m.state.x[0],30);
        assert_eq!(m.state.x[E],1);
        assert_eq!(m.state.r,one(i));
        assert_eq!(m.state.h,0)
    }
}
'''
    files['actions.rs']=patch(files['actions.rs'],'if (102..=120).contains(&act){','if (102..=120).contains(&act)||(232..=244).contains(&act){')
    files['swarm.rs']=patch(files['swarm.rs'],'102..=117 => 4 * (a - 101),','102..=117 => 4 * (a-101),232..=244=>132+4*(a-232),')
def host(y):
    y=patch(y,'102..=117=>Some((a as usize-102,false)),','102..=117=>Some((a as usize-102,false)),232..=244=>Some((a as usize-216,false)),')
    return patch(y,'if (102..=117).contains(&a){4}','if (102..=117).contains(&a)||(232..=244).contains(&a){4}')
