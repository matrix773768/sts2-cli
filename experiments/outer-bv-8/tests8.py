"""Public invariance, fallbacks, training masks, equality threshold and native identities."""
from bv import *
import unittest
import public8 as pub
import labels8 as labels
from copy import deepcopy
sys.path.insert(0,str(H))
import bv8_ref
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from od_models import qualify
        cls.qualify=staticmethod(qualify)
        cls.a=load(U/'parity'/f"{roles()['engineering'][0]}-L.gz")
        w=cls.a['world'];cls.w=w
        by={q['step']:q for q in cls.a['query']}
        cls.rows=list(pub.candidates(cls.a))
        cls.q=[pub.query(w,r,by[r['step']]) for r in cls.rows]
    def test_progress(self):
        for i,points in enumerate(self.w['maps'],1):
            for y in range(17):
                t=pub.progress(dict(act=i,pos=[2,y]),points)
                self.assertEqual(t,min(1,max(0,(y-1)/(15-i))))
                self.assertAlmostEqual(sum(pub.weights(t)),1)
                self.assertEqual(pub.weights(t),bv8_ref.weights(t))
    def test_ties_threshold(self):
        ids=[19,47,8,2]
        v=[[.5]*3,[4.]*3,[.5]*3,[1.]*3]
        self.assertEqual(pub.select(v,ids,2,8,1.,'T')[0],8)
        self.assertEqual(pub.select(v,ids,2,47,1.,'T')[0],19)
        v[3]=[.99999]*3
        self.assertEqual(pub.select(v,ids,2,47,1.,'T')[0],2)
        for a in 'FPT':
            for i in range(101):
                t=i/100
                self.assertEqual(pub.select(v,ids,2,47,t,a)[0],bv8_ref.choose(dict(zip(ids,v)),47,2,t,a)[0])
        v[1][2]=float('nan')
        with self.assertRaises(ValueError):pub.select(v,ids,2,47,.1,'P')
    def test_rejections(self):
        q=self.q[0]
        self.assertEqual(self.qualify(q),'candidate')
        self.assertEqual(self.qualify(dict(q,after=True)),'post_boss')
        self.assertEqual(self.qualify(dict(q,boss=None)),'no_risk')
        a=deepcopy(q);a['decision']['candidates'][2]['projection']=None
        self.assertEqual(self.qualify(a),'projection')
        b=deepcopy(q);b['legal'].reverse()
        self.assertEqual(self.qualify(b),'menu')
        self.assertEqual(self.qualify(dict(q,bundle=[['x']])),'bundle')
    def test_masks(self):
        r=self.rows[-1]
        a=deepcopy(self.a);a['status']='ActionLimit'
        y=labels.future(a,r)
        self.assertIsNone(y[20]);self.assertIsNone(y[19])
        self.assertIsNotNone(y[18])
        before=len(self.w['settled'])
        a['world']['settled']=[f for f in self.w['settled'] if f['entry_step']<=r['step']]
        a['world']['od_entries']=a['world']['od_entries'][:1]
        a['status']='Death'
        y=labels.future(a,r)
        self.assertEqual(y[:3],[None,0,0]);self.assertEqual(y[15:],[None,None,None,0,0,None])
        self.assertGreater(before,len(a['world']['settled']))
    def test_no_future(self):
        from scoring import Reader
        actor=Reader('pilot')
        for q in [self.q[1],self.q[-1]]:
            p=actor.choose(q,'P')
            j=deepcopy(q)
            j.update(seed=9876,preallocated='private',future=[{'win':1}],key=21)
            j['public']['hidden']=['FakeCard']
            self.assertEqual(p,actor.choose(j,'P'))
            x=deepcopy(q);x['public']['deck'].reverse()
            b=pub.builds(pub.visible(x),x['decision']['candidates'])
            self.assertEqual(pub.fingerprint(b[0]),pub.fingerprint(dict(b[0],deck=b[0]['deck'][::-1])))
    def test_cap(self):
        for s,q in ((6000,.75),(1000,.4),(0,.5)):
            self.assertEqual(int(s*q*.75/4)//64,bv8_ref.capacity(s,q,4)['64_world_blocks'])
if __name__=='__main__':unittest.main()
