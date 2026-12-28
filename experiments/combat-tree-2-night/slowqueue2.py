"""Bygone counts parent on exit. During a pending recall no other plays are legal."""
from build1 import replace as patch
def engine(files,local):
    y=files['chance.rs']
    k='    let z = if unplayable(c)'
    y=patch(y,k,'''    // In normal play the Havoc caller has already counted its card.
    // forced() is also directly exercised at the zero baseline.
    let slow_parent=g.enemy==120 && g.cards[hand].kind==HAVOC && s.x[SLOW]>0;
    if slow_parent{s.x[SLOW]-=1}
'''+k)
    k='        b.x[REFLECTED] += z.cost;'
    y=patch(y,k,'''        if slow_parent{b.x[SLOW]+=1}
'''+k)
    files['chance.rs']=y+'\n'+local('slowqueue')
