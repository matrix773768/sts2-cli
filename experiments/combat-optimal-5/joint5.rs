// A Cartesian product of two independent enemy states. Encode the
// consecutive CLUMP_SHOT marker separately to keep the product within six
// public observation codes. Dead lanes contribute a point mass.
const CLARITY:usize=79;
fn twigs_and_spores(g:&Game,s:&mut State,m:u8)->u8{
    let y=&mut s.x;
    let m1=m/3;
    let mut fly=spores(y,m%3);
    y[BOOST]=0;
    if fly==0{fly=1}
    if g.enemy==129{
        if y[0]==0{return fly}
        if m1==0{
            let k=(0..g.n).find(|&j|g.cards[j].kind==25).unwrap();
            add(&mut s.r,k);
            add(&mut s.r,k);
            return fly<<3
        }
        return fly
    }
    let (rest,bite)=if y[0]==0{(true,false)}else if m1==0{
        let k=(0..g.n).find(|&j|g.cards[j].kind==25).unwrap();
        add(&mut s.r,k);
        (false,true)
    }else{(true,y[LEAF_M]==0)};
    y[LEAF_M]=m1;
    let mask=u8::from(rest)*fly+u8::from(bite)*(fly<<3);
    assert!(matches!(mask.count_ones(),1|2|4));
    mask
}
