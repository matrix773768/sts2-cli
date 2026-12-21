import unittest
from micro import Entity, Event, State, rollout, reach, Limit, replace

def mock(a,e,s):
    topic,out,n=a.syntax
    if a.owner!=e.owner or not a.active or e.tag!=topic:
        return [(1,())]
    return [(1,(Event(out,n,a.owner),))]

def run_case(packet,actors=(),state=State(),**limits):
    return rollout(state,actors,[(1,packet)],mock,**limits)

class Tests(unittest.TestCase):
    def test_threshold(self):
        # Same mean, different probability. Branches must remain distinct.
        a=rollout(State(),[],[(.5,(Event('guard',6),)),(.5,(Event('guard',10),))],mock)
        b=run_case([Event('guard',8)])
        self.assertEqual(sum(t.p*t.state.block for t in a),b[0].state.block)
        self.assertEqual((reach(a,8),reach(b,8)),(.5,1))
    def test_chain(self):
        actors=[Entity(1,'power',('burn','guard',3)),Entity(2,'relic',('guard','hit',4)),
                Entity(3,'enemy',('burn','hit',7),1),Entity(4,'card',('idle','hit',8))]
        b,=run_case([Event('burn')],actors)
        self.assertEqual((b.state.block,b.state.hp),(3,36))
        self.assertEqual([z for _,z in b.trace],[(1,),(2,),()])
        self.assertEqual(run_case([Event('burn')],[replace(actors[0],active=False)]+actors[1:])[0].state,State())
    def test_hits(self):
        paths=rollout(State(hp=9,shield=4),[],[(.5,[Event('hit',6)]*2),(.5,[Event('hit',3)]*4)],mock)
        self.assertTrue(all(p.state.hp==1 for p in paths))
        b,=run_case([Event('hit',9),Event('guard',4)],state=State(hp=5))
        self.assertEqual((len(b.trace),b.state.block,b.state.hp),(1,0,0))
    def test_guards(self):
        x=Entity(1,'power',('x','x',1))
        with self.assertRaises(Limit): run_case([Event('x')],[x],max_events=3)
        with self.assertRaises(Limit): rollout(State(),[],[(.4,()),(.6,())],mock,max_paths=1)
        with self.assertRaises(ValueError): run_case([Event('x')],[x,x])
        with self.assertRaises(ValueError): run_case([Event('guard',7.976)])
        with self.assertRaises(ValueError): rollout(State(),[],[(.7,())],mock)
    def test_repeated(self):
        b,=run_case([Event('a')]*2,[Entity(i,'power',('a','guard',3)) for i in (5,9)])
        self.assertEqual(b.state.block,12)
if __name__=='__main__': unittest.main(verbosity=2)
