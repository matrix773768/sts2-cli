"""Recurring draws in a deck that can permanently change one card's price."""
from build1 import replace as patch

import itertools,hello2
WIDTH=hello2.WIDTH[:]
WIDTH[12:14]=[3,1]
POS=list(itertools.accumulate([0]+WIDTH))[:-1]
def engine(files,local):
    y=files['position.rs']
    for old,new in [(hello2.WIDTH,WIDTH),(hello2.POS,POS),([j for j,n in enumerate(hello2.WIDTH)for i in range(n)],[j for j,n in enumerate(WIDTH)for i in range(n)])]:
        y=patch(y,','.join(map(str,old)),','.join(map(str,new)))
    y=patch(y,'(28|29,127)|(47,123|203)','(28|29,127)|(47,123|203)|(32,122)|(33|34,206)')
    files['position.rs']=y
    y=files['dealing.rs']
    y=patch(y,'if k<12{','if k<12 && g.enemy!=206 && g.enemy!=122{')
    files['dealing.rs']=y+local('hx')
    # In HX the permanent zero is stored in FREE_COPY. Never piggyback
    # a high index on the glyph/mask arrays or the H coupon interface.
    files['items.rs']=patch(files['items.rs'],'h_cut(k,&s.x)','if matches!(s.x[ROOM],122|206){0}else{h_cut(k,&s.x)}')
    y=files['redraw.rs']
    y=patch(y,'    if has_strike(*z, j) {','    if g.n<16 && has_strike(*z, j) {')
    y=patch(y,'    z.x[GLYPH + g.n] = z.x[GLYPH + j];','''    if g.n<16{z.x[GLYPH + g.n]=z.x[GLYPH+j]}
    else {assert!(g.n==33 && g.enemy==206 && j<33)}''')
    files['redraw.rs']=y
    y=files['menu.rs']
    y=patch(y,'            let mask=match s.x[CHOICE]', '''            if s.x[CHOICE]==INSANITY{
                if touchable(g,&s,j){v[n]=184+j as u8;n+=1}
                continue
            }
            let mask=match s.x[CHOICE]''')
    files['menu.rs']=y
    y=files['actions.rs']
    files['actions.rs']=patch(y,'change_price(g, z, act as usize - 65);','change_price(g,z,if act>=200{act as usize-184}else{act as usize-65});')
