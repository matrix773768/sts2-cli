"""Extra singleton public zone for discard, returned top, hand, exhaust and draw."""
from build1 import replace as patch
def engine(files,local):
    y=patch(files['aqua.rs'],'matches!(s.x[ROOM],SOUL|201) && s.x[CURSE]==n','matches!(s.x[ROOM],SOUL|201|VANTOM) && s.x[CURSE]==n')
    files['aqua.rs']=y+'\n'+local('extra')
    y=files['dealing.rs']
    k='        let k = z.x[TOP] as usize - 1;'
    y=patch(y,k,'''        if onboard(z,1)&&z.x[TOP]==17{
            z.x[CURSE]=2;on_draw(z,1);m.draw-=1;pop_top(z);continue;
        }
'''+k)
    k='    if onboard(&s,1){return include_curse(g,m,s,n,physical_slots)}'
    y=patch(y,k,k+'''
    if onboard(&s,4) && size(s.b)<n{
        return recycled_curse(g,m,s,n,physical_slots)
    }''')
    files['dealing.rs']=y
    y=patch(files['items.rs'],'        44 => {\n            if s.h != 0 {','        44 => {\n            if s.h != 0 || onboard(s,2){')
    files['items.rs']=y
    y=patch(files['redraw.rs'],'''        let j = act as usize - 65;
        take(&mut s.h, j);
        add(&mut s.r, j);''','''        if act==121{
            assert!(onboard(s,2));s.x[CURSE]=4;
        }else{
            let j=act as usize-65;
            take(&mut s.h,j);add(&mut s.r,j);
        }''')
    files['redraw.rs']=patch(y,'if act == 81 || s.h == 0 {','if act == 81 || s.h == 0 && !onboard(s,2) {')
    y=files['menu.rs']
    k='        let items = if matches!('
    y=patch(y,k,'''        if (s.x[CHOICE]==REDRAW && onboard(&s,2))||(s.x[CHOICE]==9 && onboard(&s,4)){
            buf[n]=121;n+=1;
        }
'''+k)
    k='    for a in (0u8..=97).rev() {'
    y=patch(y,k,'''    if matches!((s.x[CHOICE],s.x[CURSE]),(9,4)|(REDRAW,2)) && s.x[ROOM]==VANTOM{
        v[n]=121;n+=1;
    }
'''+k)
    files['menu.rs']=y
    y=files['actions.rs']
    y=patch(y,'    if act >= 102 {','    if act >= 102 && act!=121 {')
    y=patch(y,'    if (65..82).contains(&act) {','    if (65..82).contains(&act) || act==121 {')
    k='        take(&mut z.r, k);\n        if z.x[CHOICE] == 9 {'
    y=patch(y,k,'''        if act==121{
            assert!(onboard(z,4)&&z.x[CHOICE]==9);
        }else{take(&mut z.r,k);}
        if z.x[CHOICE] == 9 {''')
    k='            add(&mut z.b, k);\n            push_top(z, k);\n            z.x[CHOICE] = 0;'
    y=patch(y,k,'''            if act==121{top_curse(z)}
            else{add(&mut z.b,k);push_top(z,k)}
            z.x[CHOICE] = 0;''')
    k='        19 => {\n            if z.r != 0 {\n                if size(z.r) == 1 {'
    y=patch(y,k,'''        19 => {
            if onboard(z,4)&&z.r==0{
                top_curse(z)
            }else if z.r != 0 {
                if size(z.r) == 1 && !onboard(z,4) {''')
    files['actions.rs']=y
