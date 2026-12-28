"""Exhausting parent plus optional discard recovery. No second general queue."""
from tnenv import *
from build1 import replace as patch
def engine(files,local):
    y=files['actions.rs']
    k='    let mut o = play_inner(g, s, act);'
    y=patch(y,k,'''    if matches!(act,88..=90|93) && s.x[CHOICE]==0 && s.x[TWICE]>0 && restricted(&s){
        let k=usize::from(s.x[CHEAP]-1);
        if g.cards[k].hit>0{return repeat_card(g,s,act,k)}
    }
'''+k)
    k='if (1..=3).contains(&s.x[CHOICE]) && o.state.x[CHOICE] == 0 {'
    y=patch(y,k,k+'''
        if s.x[PARENT]>0{
            let h=usize::from(s.x[PARENT]-1);
            assert_eq!(g.cards[h].kind,HAVOC);
            o.state.x[PARENT]=0;o.state.x[WAIT]=0;
            assert_eq!(o.draw,0);
            // No exhaust-draw enchantment in the admitted recovery queue.
            add(&mut o.state.r,h);
        }''')
    files['actions.rs']=y
    y=files['chance.rs']
    y=patch(y,'assert!(can_collect(c));','assert!(can_collect(c)||c.kind==20);')
    y=patch(y,'let z = if unplayable(c) || smogged(g, &s, c) {','let z = if unplayable(c) || smogged(g, &s, c) || g.enemy==BEAST && s.x[RINGING]==2 {')
    y=patch(y,'        assert_eq!(s.x[CHEAP], 0);','''        let held=s.x[CHEAP];
        if held!=0{assert!(s.x[EDGE]>0 && s.x[CHOICE]==0)}''')
    k='        assert!(matches!(a.state.x[CHOICE], 0 | 9));'
    y=patch(y,k,'''        if held!=0{
            assert_eq!(a.state.x[CHEAP],0);
            a.state.x[CHEAP]=held
        }
        if c.kind==20 && a.state.x[CHOICE]!=0{
            assert!((1..=3).contains(&a.state.x[CHOICE]));
            a.state.x[WAIT]=k as u8+1;
        }else{assert!(matches!(a.state.x[CHOICE],0|9));}''')
    y=patch(y,'            suspend_chain(b, hand, &[])','''            if (1..=3).contains(&b.x[CHOICE]){
                assert_eq!(b.x[PARENT],0);assert_eq!(g.cards[hand].kind,HAVOC);
                b.x[PARENT]=hand as u8+1
            }else{suspend_chain(b, hand, &[])}''')
    files['chance.rs']=y+'\n'+local('hang')
    y=files['effects.rs']
    y=patch(y,'    assert!(can_collect(c));','    assert!(can_collect(c) || c.kind==FEED && g.enemy==PHROG && s.x[MAX_LIFE]!=0);')
    files['effects.rs']=y
    # On Havoc decks, taking an unrecognized forced-play card can create
    # an unexecutable future. Retain all three visible options, with a
    # deterministic response over a conservative print list.
    y=files['generation.rs']
    for get in ['result_at','catalog_at']:
        k='        let Ok(c)=result_at(id) else{return 0};'if get=='result_at'else'    let Ok(c)=catalog_at(id) else{return 0};'
        y=patch(y,k,k+'''
    if g.cards[..g.n].iter().any(|c|c.kind==HAVOC) && !matches!(c.kind,4|5|11|12|15|16|23|26|28|29|32|86|104|105|108|114|115){return 0}''')
    files['generation.rs']=y
def driver(s):
    k='.all(|&c| matches!(c.kind, 40 | 99) || can_collect(c)),'
    return patch(s,k,''' .all(|&c| matches!(c.kind, 40 | 99) || can_collect(c)
                    || c.kind==20 && game.cards[..game.n].iter().any(|c|c.kind==40)
                    || c.kind==137 && game.enemy==128),''')
