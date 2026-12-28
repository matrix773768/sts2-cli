"""Single discounted duplicate in a generated hand. Measure full attacks before fractional rounding."""
from build1 import replace as patch
def engine(files,local):
    y=files['actions.rs']
    k='        raw=raw.saturating_sub(siphon(&s.x) as u16);'
    y=patch(y,k,'''        let centi=if id==THRASH{
            let base=(100*raw as u32+fold_units(s) as u32).saturating_sub(100*siphon(&s.x) as u32);
            base*(if s.x[NIB]==10{2}else{1})*(if s.x[TRIPLE_HIT]!=0{3}else{1})
        }else{0};
'''+k)
    y=patch(y,'                if vul == 3\n                    && (s.x[PAPER_PHROG]', '''                if id==THRASH{
                    let v=if vul==3{vulnerability(&s,target)}else{4};
                    let slow=10+if g.enemy==120{s.x[SLOW]as u64}else{0};
                    (centi as u64*mul as u64*v as u64*slow/400000).min(255)as u8
                }else if vul == 3
                    && (s.x[PAPER_PHROG]''')
    y=patch(y,'''                } else if id == THRASH {
                    ((raw as u32 * 100 + fold_units(s) as u32) * mul as u32 * vul as u32 / 20000)
                        .min(255) as u8
''','')
    # Check a hit before it consumes the last application of Slippery.
    k='let slipped = z.x[SLIP] & (1 << target) != 0;'
    y=patch(y,k,'''let slipped = z.x[SLIP] & (1 << target) != 0 ||
                (target==0 && ((z.x[ROOM]==VANTOM && z.x[SLICK]>0)||(z.x[ROOM]==SOUL && z.x[VAPOR]>0)));''')
    files['actions.rs']=y
    y=files['generation.rs']
    k='    child.strikes += strike(c.kind) as u8;'
    y=patch(y,k,'''    if price_duplicate(g,c,j) {
        assert_eq!(s.x[MARK+g.n],1);
        child.cards[g.n]=c;
        child.bins[g.n]=1+j as u8;
        child.n+=1;
    }
'''+k)
    k='    s.x[LIVE] = id;\n    if strike(c.kind) {'
    y=patch(y,k,'''    if price_duplicate(g,c,k){partition_price(&mut s,k,g.n);}
'''+k)
    files['generation.rs']=y+'\n'+local('strata')
    y=files['effects.rs']
    k='                for _ in 0..n {\n                    take(&mut s.h, j);\n                    add(&mut s.h, dest);'
    files['effects.rs']=patch(y,k,'''                if s.x[CHEAP]==1+j as u8{s.x[CHEAP]=1+dest as u8}
'''+k)
