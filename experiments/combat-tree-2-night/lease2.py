"""Fixed visible potion response and a retired slot for the one-use power."""
from build1 import replace as patch
def engine(files,local):
    s=files['generation.rs']
    k='    let c = result_at(s.x[LIVE])?;\n    let j = if s.x[OVERFLOW]'
    s=patch(s,k,'''    let c = result_at(s.x[LIVE])?;
    if full_beast(s) && s.x[LIVE]!=73{
        if g.n!=16 || !persistent(c.kind) || !(g.cards[15].kind==OFFER || g.cards[15]==c){
            return Err(Fault::Unsupported)
        }
        let mut child=g.clone();child.cards[15]=c;
        return Ok(Some(child))
    }
    let j = if s.x[OVERFLOW]''')
    s=patch(s,'        slot(g, c)?\n    };\n    let k = if size(s.h)','        gift_slot(g,&s,c)?\n    };\n    let k = if size(s.h)')
    s=patch(s,'        let Ok(j)=slot(g,c) else{return 0};','        let Ok(j)=gift_slot(g,s,c) else{return 0};')
    s=patch(s,'if !restricted(s) || s.x[CHEAP]!=0 || size(s.h)>=10','if !restricted(s) || s.x[CHEAP]!=0 || lacking(s)==0')
    files['generation.rs']=s+'\n'+local('lease')
    files['aqua.rs']=patch(files['aqua.rs'],'s.x[ROOM]==SOUL && s.x[CURSE]==n',
                            'matches!(s.x[ROOM],SOUL|201) && s.x[CURSE]==n')
