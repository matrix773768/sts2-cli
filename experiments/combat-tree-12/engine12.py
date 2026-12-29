"""The end-of-hand callbacks have already been queued by the time a burn kills."""
from build12 import *
import rules11
VERSION12='queue1'
def revised():
    try:src=rules11.revise()
    finally:inputs()  # restore current host output after reading the immutable parent
    k='engine/aqua.rs'
    src[k]=once(src[k],"        if t.won(){break}","        if defeated(&t.x){break}")+"""
#[test]
fn pay_hand_after_counter_kill(){
    let mut g=Game::default();g.n=1;g.cards[0].kind=BECKON;g.enemy=SOUL;
    for (enemy,player,stack,cost,life) in [(5,14,2,12,2),(10,22,3,18,4),(5,9,3,137,0)]{
        let mut s=State::default();
        s.x[0]=enemy;s.x[INFERNO]=6;s.x[BURN]=1;s.h=stack;
        s.x[LIFE]=player;s.x[MAX_LIFE]=80;
        assert_eq!(beckon_fees(&g,&mut s),cost);
        assert_eq!(s.x[LIFE],life);assert_eq!(s.x[0],0);
    }
}
"""
    src['tree.rs']=engine()
    return src
if __name__=='__main__':
    f=rules11.build
    types.FunctionType(f.__code__,dict(vars(rules11),verify=verify,revise=revised,save=save,OUT=OUT))(sys.argv[1])
