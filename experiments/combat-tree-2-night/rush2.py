"""Dynamic attack plus permanent retrieval upgrades on the wide ABI."""
from build1 import replace as patch
def engine(files,local):
    import hardships
    w=hardships.env()
    table=[]
    for j,name in enumerate(w.wire6.catalog(),1):
        k,u,e,h,b,t=w.math5.val(w.wire7.levels7()[name])
        assert u==1
        table.append(f'        {j}=>({k},{e},{h},{b},{t}), // {name}')
    assert len(table)==33
    y=files['api.rs']
    files['api.rs']=patch(y,'if self.n>16 && !simple &&','if self.n>16 && !simple && !rush(self) &&')
    y=files['generation.rs']
    k='    if pair_domain(s){return pair_view(g,s).map(Some)}'
    y=patch(y,k,'''    if rush(g)&&s.x[LIVE]!=0{return viewed(g,s.x[LIVE]).map(Some)}
'''+k)
    k='    if den == 33 {'
    y=patch(y,k,'''    if den==33 && rush(g){
        if m.draw!=0{return Err(Fault::Unsupported)}
        return draw_weapon(g,s,1+ticket as u8)
    }
'''+k)
    k='pub fn generation_mass(m: &Move) -> Option<u64> {'
    y=patch(y,k,k+'''
    if m.state.x[ROOM]==FALLS && m.state.x[FORK]==DIRECT_FORK && m.draw>0{return None}''')
    files['generation.rs']=y+'\n'+local('rush').replace('/* UPGRADE */','\n'.join(table))
    y=files['dealing.rs']
    k='    if m.state.x[FORK]==253{return jackpot(g,m,physical_slots)}'
    files['dealing.rs']=patch(y,k,k+'''
    if rush(g) && m.state.x[FORK]==DIRECT_FORK && m.draw>0{return rush_joss(g,m,physical_slots)}''')
    y=files['actions.rs']
    k='        if o.state.x[SPINNER] != 0\n            && o.draw == 0'
    files['actions.rs']=patch(y,k,k+'\n            && !(rush(g)&&o.state.x[FORK]==DIRECT_FORK)')
    y=files['powers.rs']
    k='            let dest = if c.up > 0 {'
    y=patch(y,k,'''            let dest = if rush(g){
                if c.up==0{k+1}else{k}
            }else if c.up > 0 {''')
    k='            take(&mut z.r, k);\n            if size(z.h) < 10 {'
    y=patch(y,k,'''            take(&mut z.r, k);
            if rush(g) && k!=dest {
                assert_eq!((c.kind,1),(g.cards[dest].kind,g.cards[dest].up));
                if k<16 && g.bins[k]==0 && z.x[MARK+k]!=0{
                    assert_eq!(count(z.h|z.b|z.r,k),0);
                    assert_eq!(count(z.h|z.b|z.r,dest),0);
                    let v=std::mem::take(&mut z.x[MARK+k]);
                    z.x[MARK+dest]=v.min(g.cards[dest].energy);
                }
            }
            if size(z.h) < 10 {''')
    files['powers.rs']=y
    y=files['menu.rs']
    files['menu.rs']=patch(y,'}else if count(s.h,j)>0 && !locked(g,s,c)','}else if count(s.h,j)>u8::from(s.x[CHEAP]as usize==j+1) && !locked(g,s,c)')
