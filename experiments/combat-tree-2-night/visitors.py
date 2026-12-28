"""Four printing adapters inside the explicitly gated card / relic contexts below."""
from tnenv import *
from build1 import replace as patch
CARDS=['CrescentSpear','FocusedStrikeCard','EnfeeblingTouch','PanicButton']
EXIST=['Cleanse','NullCard']
def extend(files,local):
    files['lib.rs']+='\nmod guests;pub(crate) use guests::*;\n'
    files['guests.rs']=local('guests')
    files['api.rs']=patch(files['api.rs'],'INJURY..=DUAL','INJURY..=AFTER')
    files['position.rs']=patch(files['position.rs'],'3 | 33 | 36 | VOID8','3 | 33 | 36 | VOID8 | FEEBLE')
    files['effects.rs']=patch(files['effects.rs'],'ethereal(c) || c.kind == SADNESS','(c.kind!=FEEBLE && ethereal(c)) || c.kind == SADNESS')
    files['listeners.rs']=patch(files['listeners.rs'],'    if c.kind == CLASH {','    if c.kind==SPEAR{return s.x[STAR_LO]==0 && s.x[STAR_HI]==0}\n    if c.kind == CLASH {')
    files['events.rs']=patch(files['events.rs'],'                | SOLAR8','                | SOLAR8 | FOCUSED | EPIC')
    s=files['actions.rs']
    k='    take(&mut z.h, k);\n    if cheap {'
    s=patch(s,k,'''    if c.kind==SPEAR {
        let n=u16::from_le_bytes([z.x[STAR_LO],z.x[STAR_HI]])-1;
        [z.x[STAR_LO],z.x[STAR_HI]]=n.to_le_bytes();
        // This capability admits a single star-cost card (the resolving
        // spear itself). Play is one of the five piles in the count.
        op.base+=2+c.up;
    }
'''+k)
    s=patch(s,'DUAL=>copy_first(z,1+c.up),','''DUAL=>copy_first(z,1+c.up),
        AFTER=>{ z.x[PET]+=6+3*c.up;exhaust=true; }
        SPEAR=>(),
        FOCUSED=>z.x[TEMP_FOCUS]+=1+c.up,
        FEEBLE=>reduce_now(g,z,j,8+3*c.up),
        BUTTON=>{
            z.x[NO_CARD_GUARD]+=2;
            exhaust=true;
        }''')
    files['actions.rs']=patch(s,'} else if frail\n        || armor','} else if denies(&z.x) || frail\n        || armor')
    s=files['powers.rs']
    files['powers.rs']=patch(s,'if value == 0 || times == 0 {','if (card && denies(&z.x)) || value == 0 || times == 0 {')
    s=files['enemies.rs']
    # An allied Osty can redirect each unblocked powered hit. Removing
    # damage from the turn total after pay() corrupts finite life and can
    # consume a revival before the redirect.
    s=patch(s,'''    let pet = out.cost.min(s.x[PET]);
    out.cost -= pet;
    out.state.x[PET] -= pet;''','')
    files['health.rs']=patch(files['health.rs'],'            take_damage(o, &mut shield, amount);','''            let saved=if o.state.x[BARRIER]>0{0}
                else{amount.saturating_sub(shield).min(u16::from(o.state.x[PET]))};
            o.state.x[PET]-=saved as u8;
            take_damage(o,&mut shield,amount-saved);''')
    files['enemies.rs']=patch(s,'    start_guard(y, incoming);','    if y[ROOM]==VISIT{retire(y)}\n    start_guard(y, incoming);')
def verify(g,s,b):
    if s[380]!=199:return b
    if g.count[215]:assert b['stars']==s[374]+256*s[375]
    p=dict(b['powers'])
    assert p.pop('FocusedStrike',0)==p.pop('Focus',0)==s[381],(p,s[381])
    assert p.pop('NoBlock',0)==s[382]
    enemies=[]
    for e in b['enemies']:
        if not e['hp']:enemies.append(e);continue
        q=dict(e['powers'])
        n=q.pop('EnfeeblingTouch',0)
        if n:q['ManglePower']=q.get('ManglePower',0)+n
        enemies.append(dict(e,powers=list(q.items())))
    return dict(b,powers=list(p.items()),enemies=enemies)
def gate(g,f):
    names={c['kind'] for c in f['deck']}
    if not names&set(CARDS+EXIST):return
    assert not names&{'HellraiserCard','InfernalBlade','Armaments','JugglingCard','Havoc','Cascade','PrimalForce','AggressionCard'}
    assert not (g.gen or g.pp or g.razor or g.touch or g.variants or g.sale or g.tangled)
    if 'CrescentSpear' in names:
        # Solar Strike adds stars. The spear consumes one.
        assert g.count[215]==1 and not g.count[49] and not g.count[94]
        assert not set(g.original_pots)&{'Duplicator','DistilledChaos'}
        assert not names&{'Begone','RefineBlade','KinglyKick','Radiate','Furnace','WroughtInWar'}
        assert all(c['damage']==8 for c in f['deck']if c['kind']=='CrescentSpear')
    if 'FocusedStrikeCard'in names:
        assert not any(g.count[k]for k in range(187,195))
    if 'EnfeeblingTouch'in names:
        assert not names&{'Mangle'} and 'ShacklingPotion'not in g.original_pots
        assert len(f['board']['enemies'])<=3
    if 'PanicButton'in names:
        assert not names&{'RageCard','Entrench','SecondWind','JuggernautCard'}
        assert not set(g.rel)&{'Vambrace','FoamFinger','HornCleat','Anchor'}
    if 'Cleanse'in names:
        assert not names&{'Headbutt','DarkEmbraceCard','FeelNoPainCard','HellraiserCard'}
        assert not set(g.rel)&{'CharonsAshes','JossPaper'}
    g.visitor=True
