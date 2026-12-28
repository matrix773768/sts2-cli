"""A skill from the full list. Generation and action coverage are separate."""
from build1 import replace as patch
# Exactly 19/27 executions in this version. Each physical printed result
# has its own ticket even if the restricted search declines to play it.
REFUSE={96,102,107,110,112,114,115,119}
def engine(files,local):
    import market
    y=patch(files['api.rs'],'INJURY..=AFTER|252|TRICK|BOLAS)','INJURY..=AFTER|252|TRICK|BOLAS|DISTRACT)')
    files['api.rs']=y
    k='    if c.kind==SPEAR'
    files['listeners.rs']=patch(files['listeners.rs'],k,'    if c.kind==SHELVED{return true}\n'+k)
    y=files['generation.rs']
    k='        DIRECT_FORK => Some(33),'
    y=patch(y,k,k+'\n        DISTRACT=>Some(27),')
    k='    if id>=96{return catalog_at(id)}'
    y=patch(y,k,'    if (179..=205).contains(&id){return skill_at(id-83)}\n'+k)
    k='    if mixed(&s) && den==WHITE_DEALS {'
    y=patch(y,k,'''    if den==27 {
        if m.draw!=0 || g.n>=TYPES || size(s.h)>=10{return Err(Fault::Unsupported)}
        let mut t=give(g,s,179+ticket as u8)?;
        // Cascade is X-cost. The native turn grant deliberately skips it.
        if ticket==6{t.x[CHEAP]=0}
        return Ok(t)
    }
'''+k)
    book=market.get(market.books()[0])['cards']
    seq=[]
    for i in range(96,123):
        name,c=market.cards()[i];native=book[name]
        if i in REFUSE:
            c=(249,0,max(native['base_cost'],0),0,native['block'],int(native['target']=='Enemy'))
        assert c and c[3]==0 and not c[1]
        seq.append(f'{i}=>{(c[0],*c[2:])}, // {name}')
    files['generation.rs']=y+'\n'+local('scatter').replace('/* CARDS */','\n        '.join(seq))
    y=files['actions.rs'];k='        BLADE => {'
    y=patch(y,k,'''        DISTRACT=>{
            assert!(z.x[EDGE]==0 && z.x[CHEAP]==0 && z.x[STICKS]==0);
            z.x[FORK]=DISTRACT;
            exhaust=true
        }
'''+k)
    files['actions.rs']=y

def wire(v):
    # On the 16-slot ABI a variant of slot 15 can never appear in a
    # later slot. Preserve every addressable alias (up through slot 14).
    assert '(236..252).contains(&game.cards[j].kind)' in v
    return patch(v,'(236..252).contains(&game.cards[j].kind)','(236..251).contains(&game.cards[j].kind)')
