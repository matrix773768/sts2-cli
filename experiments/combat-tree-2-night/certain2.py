"""The v0.113 dispatcher uses draw=1 as a Sword Boomerang signal."""
from build1 import replace as patch
import swordage
def apply(v,local):
    v=swordage.apply(v,local)
    v=patch(v,'m.turn || m.draw!=0 || m.state.x[FORK]!=43','m.turn || m.draw!=1 || m.state.x[FORK]!=43')
    k='        let (d,v)=branches(here,m,false);'
    return patch(v,k,'''        if m.after>=here.n||here.cards[m.after].kind!=43{return f}
'''+k)
