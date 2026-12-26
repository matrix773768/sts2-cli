"""Compile a typed, bounded record into existing generic timing points."""
from parse3s import *
from forge_ss import source_ss
CH={'Strength':'STR','Thorns':'THORNS','Rupture':'BLOOD','Plating':'PLATE','Pyre':'BONUS_ENERGY'}
def make(keys):
    codes=list(math5.KINDS[:118]);rows={}
    assert len(codes)==118
    for k in sorted(keys):
        m=extract(k)
        if k not in codes:codes.append(k)
        m['code']=codes.index(k)
        assert m['code']<200 and codes.count(k)==1
        rows[k]=m
    assert len({v['code'] for v in rows.values()})==len(keys)
    return rows
def rust(rows):
    arms=[]
    for m in rows.values():
        ops=m['ops'];code=m['code'];target={'Enemy':1,'Self_':0,'Random':3}[m['target']]
        for lv,(fee,d,b)in enumerate(m['values']):
            n=0;fork=0;lane='0';amount=0;growth=0;discard='false'
            for op,*v in ops:
                if op=='hit':n=1
                elif op=='guard':assert b
                elif op=='discard_guard':discard='true'
                elif op=='multi':n=v[lv]
                elif op=='random':fork=v[lv]
                elif op=='grow_all':growth=v[lv]
                elif op=='add':lane=CH[v[0]];amount=v[lv+1]
                else:raise Unsupported('no emitter')
            assert 0<=fork<=4 and 0<=n<=4
            arms.append(f'({code},{lv})=>Recipe{{fee:{fee},strike:{d},guard:{b},target:{target},hits:{n},random:{fork},lane:{lane},add:{amount},grow:{growth},discard:{discard}}},')
    return '\n'.join(arms)
def build(rows):
    base=source_ss('final')
    assert base.encode()==(Zss/'build/final/code.rs').read_bytes()
    def edit(a,b):
        nonlocal base
        assert base.count(a)==1,a
        base=base.replace(a,b)
    edit('    let op=effect(id,c.up,price(c,s,k),c.hit,c.block,s.x[loc(VUL,j)]>0);',"""
    let rule=recipe(c);
    let mut op=effect(id,c.up,price(c,s,k),c.hit,c.block,s.x[loc(VUL,j)]>0);
    let mut id=id;
    if let Some(r)=rule{
        assert_eq!((r.fee,r.strike,r.guard,r.target),(c.energy,c.hit,c.block,c.target));
        count_recipe(c);
        id=250;
        op=Effect{fee:price(c,s,k),base:r.strike,guard:r.guard+if r.discard{size(s.r)}else{0},hits:r.hits,..Effect::default()};
    }""")
    edit('if id==HAVOC||id==SWORD{','''if let Some(r)=rule{
        if r.random!=0{
            assert!(!g.razor);
            z.x[FORK]=SWORD;o.draw=1;o.after=k;fan(z);return o
        }
    }
    if id==HAVOC||id==SWORD{''')
    edit('let hits=3+c.up;', 'let hits=recipe(c).map_or(3+c.up,|r|r.random);assert!(hits>0);')
    edit('if id==17{raw+=s.x[RAMP]as u16}','if id==17||rule.is_some_and(|r|r.grow!=0){raw+=s.x[RAMP]as u16}')
    edit('0|1|2|4|5|11|12|13|15|23|24|27|30|31|35|38|39|50=>(),','''250=>{
            let r=rule.unwrap();
            if r.add>0{z.x[r.lane]+=r.add;return o}
            if r.grow>0{z.x[RAMP]+=r.grow}
        },
        0|1|2|4|5|11|12|13|15|23|24|27|30|31|35|38|39|50=>(),''')
    edit('fn skill(c:Card)->bool{','fn skill(c:Card)->bool{if let Some(r)=recipe(c){return r.add==0 && r.strike==0}')
    edit('if !usable(g,ok,a){return false}', 'if !usable(g,ok,a)||recipe(g.cards[((a-1)/4)as usize]).is_some(){return false}')
    edit('let result=b.search(s);','COUNTERS.with(|v|v.borrow_mut().fill(0));let result=b.search(s);')
    edit('if cmd=="plan"{', '''if cmd=="uses"{
        return Ok(COUNTERS.with(|v|v.borrow().iter().enumerate().filter(|(_,n)|**n>0).map(|(i,n)|format!("{i} {n}")).collect::<Vec<_>>().join(" ")))
    }
    if cmd=="plan"{''')
    return base+'''
#[derive(Clone,Copy)]
struct Recipe{fee:u8,strike:u8,guard:u8,target:u8,hits:u8,random:u8,lane:usize,add:u8,grow:u8,discard:bool}
thread_local!{static COUNTERS:std::cell::RefCell<[u64;400]>=std::cell::RefCell::new([0;400]);}
fn count_recipe(c:Card){COUNTERS.with(|v|v.borrow_mut()[2*c.kind as usize+c.up as usize]+=1)}
fn recipe(c:Card)->Option<Recipe>{
    Some(match (c.kind,c.up){
'''+rust(rows)+'''
        _=>return None
    })
}
'''
def produce(tag,keys):
    rows=make(keys)
    assert raw(rows)==raw(make(list(reversed(keys))))
    src=build(rows)
    put3s('ir/'+tag+'.json',rows)
    gen3s(tag,src)
    print(tag,list(rows),sha(src.encode()))
def dev():
    for k in REJECT:
        try:extract(k)
        except Unsupported as err:print('rejected',k,err)
        else:raise AssertionError(k)
    body,m=meta('IronWave')
    try:parse('IronWave',body.replace('EffectResult::Resolved','unknown_listener(state);EffectResult::Resolved'),m)
    except Unsupported:pass
    else:raise AssertionError('residue')
    other=extract('TwinStrike');body,m=meta('TwinStrike')
    assert parse('TwinStrike',body.replace('state, 2)','state, 3)'),m)==[['multi',3,3]]!=other['ops']
    produce('dev',LEARN)
if __name__=='__main__':dev()
