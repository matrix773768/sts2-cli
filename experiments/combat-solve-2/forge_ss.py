from ctxss import *
import assemble,build2
def part(f):return (Hss/f).read_text()
def wide():
    path=Z2/'build/w'
    meta=read(path/'meta.json')
    code=build2.generate(meta['opt'],meta['limbs'])
    assert code.encode()==(path/'code.rs').read_bytes() and sha(code.encode())==meta['src']
    return code[:code.index('struct Bounds')].rstrip().rsplit('#[derive',1)[0]
def legacy(fast):
    s=assemble.source()
    assert s.encode()==(Zs/'build/curve/code.rs').read_bytes()
    # Old J is the controller in this compatibility test only. Substitute
    # the attack primitive, preserving its dead-lane convention.
    bridge="""
pub fn bridge(g:super::G,e:u8,d:u8,slot:super::Slot,j:usize)->(super::G,u8,u8,u8){
    let mut game=Game{enemy:g.i,n:1,..Default::default()};
    game.cards[0]=Card{kind:slot.k as u8,energy:slot.op.fee,hit:slot.op.base,target:1,..Default::default()};
    let mut s=State{h:1,b:0,r:0,x:[0;KEYS]};
    s.x[..2].copy_from_slice(&g.h);s.x[3..5].copy_from_slice(&g.q);
    s.x[6..8].copy_from_slice(&g.v);s.x[PH]=g.m;s.x[BOOST]=g.s;
    s.x[GATE]=g.w;s.x[E]=e;s.x[D]=d;assert_eq!(g.f,0);
    let a=1+j as u8;
    let m=if FAST && usable(&game,simple(&game,&s),a){short(&game,s,a)}else{play(&game,s,a)};
    let x=m.state.x;let mut y=g;y.h[j]=x[j];y.q[j]=x[3+j];y.w=x[GATE];y.v[j]=x[6+j];
    if y.h[j]==0{
        y.w=g.w;y.v[j]=g.v[j];
        if slot.k==2{if g.i==0&&g.w!=0{y.w=0}else{y.v[j]+=2}}
    }
    (y,x[E],x[D],m.cost)
}"""
    return ('mod dual{'+wide()+part('lane.rs')+bridge.replace('FAST &&',str(fast).lower()+' &&')+'}\n'+
            s.replace('Program::apply(g,e,d,slot,j)','dual::bridge(g,e,d,slot,j)'))
def source_ss(stage):
    code=(Z2/'build/w/code.rs').read_text()
    s=wide()+part('lane.rs')+part('beam.rs')
    s+='type Result5<T>=Result<T,&\'static str>;\n'+code[code.index("type Tokens<"):code.index('fn witness_rows')]
    s+=code[code.index('fn query('):code.index('    assert_eq!(cmd,"solve");')]
    s=s.replace('if cmd=="floor"{return floor5(game,s,&mut x)}','if cmd=="plan"{return plan(&game,s,&mut x)}')
    s=s.replace('if cmd=="inspect"{return inspect5(game,s,&mut x)}','')
    s=s.replace('let m=play(&game,s,a);let (d,','let m=play(&game,s,a);if usable(&game,simple(&game,&s),a){same_move(m,short(&game,s,a))}let (d,')
    s+='    Err("bad-command")\n}\n'+code[code.index('fn main()'):]
    s+=code[code.index('fn auditor_menu'):code.index('fn unit_one')]
    if stage!='start':
        from extend_ss import extend
        s=extend(s,stage)
    return s
if __name__=='__main__':
    for tag in sys.argv[1:]:
        genss(tag,legacy(tag=='jd')if tag in ['ju','jd']else source_ss(tag))
