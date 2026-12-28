"""Deferred Gardener block on a suspended automatic Headbutt."""
from dock2 import *
def engine(files):
    # Beckon is an independent unblockable hit before the next intent
    # establishes Intangible. React to each bill in its own window.
    files['aqua.rs']=patch(files['aqua.rs'],'''        if fee>0{impact(t);paid+=fee}
        if defeated(&t.x){break}''','''        if fee>0{
            impact(t);paid+=fee;
            if !defeated(&t.x){burn(t);}
        }
        if t.won(){break}''')+"""
#[test]
fn beckon_then_fade(){
    let mut g=Game::default();g.n=1;g.cards[0].kind=BECKON;g.enemy=SOUL;
    let mut s=State::default();s.h=1;s.x[ROOM]=SOUL;
    s.x[0]=117;s.x[PH]=3;s.x[INFERNO]=6;s.x[BURN]=1;
    s.x[LIFE]=65;s.x[MAX_LIFE]=80;
    let m=end_turn(&g,s);
    assert_eq!((m.cost,m.state.x[0],m.state.x[VAPOR]),(7,110,1));
}
"""
    files['enemies.rs']=patch(files['enemies.rs'],'out.cost=beckon_fees(g,&mut out.state);','out.cost=beckon_fees(g,&mut out.state);\n        if out.state.won(){out.draw=0;return out}')
    k='''    if g.enemy == GARDEN && c.hit > 0 {
        skittish(s, z)
    }'''
    s=patch(files['actions.rs'],k,'''    if g.enemy == GARDEN && c.hit > 0 {
        let before=z.x[STARTLED];
        skittish(s,z);
        if id==19 && s.x[STAMPEDE]==2 && s.r!=0 && !z.won(){
            // The native after-attack bus runs when the pick returns.
            let bits=z.x[STARTLED]^before;
            for i in 0..4{if (bits>>i)&1==1{z.x[loc(SHIELD,i)]-=7}}
            z.x[379]=bits;
        }
    }''')
    k='''        if z.x[CHOICE] == 9 {
            add(&mut z.b, k);'''
    files['actions.rs']=patch(s,k,'''        if z.x[CHOICE] == 9 {
            if g.enemy==GARDEN{
                let bits=core::mem::take(&mut z.x[379]);
                for i in 0..4{if (bits>>i)&1==1{z.x[loc(SHIELD,i)]+=7}}
            }
            add(&mut z.b, k);''')
def test(tag='v25',dst='pool25'):
    suite({'Leaf':land(3,0,0),'Tree':land(3,36000)},tag,dst,['30_4','20_5','20_7','5_8'],entry=gate24)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
