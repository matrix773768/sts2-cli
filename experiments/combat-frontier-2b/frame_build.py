"""Restore the full public projection at a nested re-decision. No relaxed randomization checks."""
from forge import *
def fix(s):
    block="""                let answer=local_choice(&d,v,&path,&rank,mix(seed^(turn as u64)),schedule,work);"""
    return once(s,block,"""                let restored=d.observe();
                let view=restored.view();
                assert!(view.menu==v.menu && view.masked==v.masked && view.run.deck==v.run.deck);
                let full=view.combat?;
                if full!=b{
                    let mut compact=full.clone();
                    compact.discard.clear();compact.exhaust.clear();compact.top.clear();
                    compact.bottom.clear();compact.bag.clear();
                    assert_eq!(&compact,b);
                }
                assert_eq!(por::rank(view,6,&path),rank);
                let answer=local_choice(&d,view,&path,&rank,mix(seed^(turn as u64)),schedule,work);""")
def corrected(tag):return fix(source(tag).decode()).encode()
if __name__=='__main__':make('g5b',look=corrected)
