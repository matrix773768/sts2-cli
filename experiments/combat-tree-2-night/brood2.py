"""Host death inside an automatic draw and draws inside host death."""
from build1 import replace as patch
def engine(files,local):
    y=files['powers.rs']
    k='    if s.x[AUTOSTRIKE]>0 && restricted(&s) && g.enemy==BEAST {'
    y=patch(y,k,'''    if s.x[AUTOSTRIKE]>0 && g.enemy==PHROG {
        return Some(crate::chain_draw::parasite(g,m,verify))
    }
'''+k)
    files['powers.rs']=patch(y,'if x[AUTOSTRIKE] == 0 || (restricted(&m.state)','if x[AUTOSTRIKE] == 0 || g.enemy==PHROG || (restricted(&m.state)')
    y=files['enemies.rs']
    k='    new_host(&mut m.state);\n    m.state.x[FORK] = 0;'
    y=patch(y,k,'''    if m.state.x[AUTOSTRIKE]!=0 && m.state.x[NEST]!=0{
        let mut first=m;
        first.state.x[NEST]=0;
        let (d,children)=spawn_mass(g,first,audit);
        assert_eq!(d,120);
        let mut after=m;
        after.draw=m.state.x[NEST];
        // The outer play is disposed only when its own draws finish.
        return crate::chain_draw::continue_draw(g,after,children,audit);
    }
'''+k)
    files['enemies.rs']=y
    files['chain_draw.rs']+='\n'+local('brood')
def host(v):
    return patch(v,'g.enemy==201 && h.m.state.x[162]!=0 && h.m.draw>=3','matches!(g.enemy,201|128) && h.m.state.x[162]!=0 && h.m.draw.max(h.m.state.x[28])>=3')
