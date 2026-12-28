"""Enable repeat plays only on an explicitly tagged representation."""
from build1 import replace as patch
def engine(files,local):
    v=files['generation.rs']
    for a,b in [
        ('s.x[ROOM]==STOKE_ROOM&&s.x[378]!=0','fire_room(s)&&s.x[378]!=0'),
        ('m.state.x[ROOM]==STOKE_ROOM &&','fire_room(&m.state) &&'),
        ('fn stoke_lock(s:&State,c:Card)','fn stoke_lock(g:&Game,s:&State,c:Card)'),
        ('s.x[ROOM]!=STOKE_ROOM || c.up>0 || s.x[378]!=0','!fire_room(s) || c.up>0 || fire_lock(g,s)'),
        ('s.x[ROOM]!=STOKE_ROOM || s.x[378]==0','!fire_room(s) || s.x[378]==0'),
        ('for &k in &s.x[378..382]{\n        if k==0{break}', '''for &k in s.x[320..336].iter().chain(s.x[378..382].iter()){
        if k==0{continue}'''),
        ('if g.n>12||g.strikes>15||s.h!=0||s.x[383]!=0||s.x[CHEAP]!=0||s.x[LIVE]!=0{','if s.h!=0||s.x[CHEAP]!=0||s.x[LIVE]!=0||s.x[STACKS]!=0{'),
        ('    s.x[383]=g.n as u8*16+g.strikes;', '''    if s.x[383]==0{
        if g.n>12||g.strikes>15||s.x[320..336].iter().any(|&x|x!=0){return Err(Fault::Unsupported)}
        s.x[383]=g.n as u8*16+g.strikes
    }else{
        if s.x[ROOM]!=195{return Err(Fault::Unsupported)}
        let mut j=s.x[320..336].iter().take_while(|&&x|x!=0).count();
        for i in 378..382{
            if s.x[i]!=0{
                if j+n as usize+usize::from(s.x[383]>>4)>=TYPES{return Err(Fault::Limit)}
                s.x[320+j]=s.x[i];s.x[i]=0;j+=1
            }
        }
    }''')]:
        v=patch(v,a,b)
    files['generation.rs']=v+'\n'+local('secondfire')
    files['listeners.rs']=patch(files['listeners.rs'],'if stoke_lock(&s,c)','if stoke_lock(g,&s,c)')
    v=patch(files['actions.rs'],'assert_eq!(z.x[ROOM],STOKE_ROOM);','assert!(matches!(z.x[ROOM],195|STOKE_ROOM));')
    files['actions.rs']=patch(v,'n<=4 && z.x[378]==0 && c.up==0','n<=4 && (z.x[ROOM]==195 || z.x[378]==0) && c.up==0')
def host(v):
    return patch(v,'136,152,232,280,376]','136,152,232,280,320,328,376]')
