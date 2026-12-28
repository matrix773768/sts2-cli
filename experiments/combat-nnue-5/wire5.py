from build5 import *
def names():
    import acquire
    acquire.base()
    import gates8 as gates
    from itertools import groupby
    kinds=list(gates.math5.KINDS)+[None]*116
    for k,v in {130:'Injury',146:'TheBombCard',140:'DaggerSpray',143:'Entrench',137:'Feed'}.items():kinds[k]=v
    pots={v:k for k,v in gates.math5.POT_CODE.items()if k}
    pots[29]='PowerPotion'
    by={}
    for enemies,i in gates.math5.FOES.items():
        for j,n in enumerate(enemies):by.setdefault((i,j),set()).add(n)
    cards=','.join(json.dumps(k or '')for k in kinds)
    p=','.join(json.dumps(pots.get(i,'')) for i in range(256))
    e=''.join(f'({i},{j})=>name("{next(iter(ns))}"),'for (i,j),ns in sorted(by.items())if len(ns)==1)
    return f'''static LABEL5:&[&str]=&[{cards}];
static POTS5:&[&str]=&[{p}];
fn enemy5(i:u8,j:usize)->u32{{match(i,j){{{e}_=>pair(i as u32,j as u32)}}}}
'''
def extend(src,d):
    for f,h in get(V/'build.json')['lib'].items():
        f=Path(f).name
        v=(V/'engine'/f).read_bytes()
        assert sha(v)==h
        if f=='lib.rs':
            v+=b"""
pub fn show5(g:&Game,s:State,k:usize,cheap:bool)->u8{
    let c=g.cards[k];
    if cheap {grant_cost(s,c)}else{price(c,s,k)}
}
pub fn intent5(g:&Game,s:State,j:usize)->(u8,u8){intent_damage(g.enemy,s,j)}
"""
        save(d/'engine'/f,v)
    lib=d/'libcombat_math_engine.rlib'
    compile5(d,'lib',['--crate-name','combat_math_engine','--cfg','feature="meter"','--crate-type','rlib','engine/lib.rs','-o',lib.name])
    header=''
    for module in ['definitions5','facts5']:
        save(d/(module+'.rs'),(HOME/(module+'.rs')).read_bytes())
        header+='mod '+module+';\n'
    src=once(src,'use combat_math_engine::*;',header+'use combat_math_engine::*;')
    src=once(src,'pub(super) fn execute(){',names()+(HOME/'mathfacts.rs').read_text('utf8')+'\npub(super) fn execute(){')
    src=once(src,'"teach5"=>','"encode5"=>dump5(&g,&mut x,file.as_mut().unwrap()),\n            "teach5"=>')
    if (HOME/'tree5.rs').is_file():
        from leaf5 import integrate
        src=integrate(src,d)
    return src,lib
