"""HN. Hero controls admit a new family of base lists under the existing common draw pool."""
from build1 import replace as patch
import itertools,morehello
WIDTH=morehello.WIDTH[:]
WIDTH[14]=4
WIDTH[41:44]=[1,1,1]
POS=list(itertools.accumulate([0]+WIDTH))[:-1]
assert sum(WIDTH)==128
def engine(files,local):
    y=files['position.rs']
    for old,new in [(morehello.WIDTH,WIDTH),(morehello.POS,POS),([j for j,n in enumerate(morehello.WIDTH)for i in range(n)],[j for j,n in enumerate(WIDTH)for i in range(n)])]:
        y=patch(y,','.join(map(str,old)),','.join(map(str,new)))
    i=y.index('    matches!((g.n,g.enemy)')
    j=y.index('    && COMMON.iter()',i)
    y=y[:i]+'''    (matches!((g.n,g.enemy),(28,127)) || (g.n>=30 && g.n<=39 && matches!(g.enemy,18|19|102|104|105|107|111|113|124|125|126|140)))
    && !g.razor && g.cards[..g.n].iter().filter(|c|c.kind==WELCOME && c.up==0).count()==1
'''+y[j:]
    files['position.rs']=y
    files['dealing.rs']=patch(files['dealing.rs'],'if k<12 && g.enemy!=206 && g.enemy!=122{','if k<12 && g.enemy==127{')
    y=files['items.rs']
    files['items.rs']=patch(y,'if matches!(s.x[ROOM],122|206){0}else{h_cut(k,&s.x)}','0')
def host(y):
    return patch(y,'!(j==26 && game.cards[j].kind==251)','!(matches!(j,15|26) && game.cards[j].kind==251)')
