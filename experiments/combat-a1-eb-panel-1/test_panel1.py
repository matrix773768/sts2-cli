"""Only synthetic scoring fixtures, with no policy runs or access to native outcomes."""
import unittest
from pair1 import *
from test_ebpanel import fixture,results,identity,meta
from flow import necessary
from identity1 import remap
class PanelTests(unittest.TestCase):
    def setUp(self):
        self.m=fixture(8).lock()
        self.pin='d'*64
        self.a=results(self.m);self.b=results(self.m,'trial')
    def score(self):
        return compare(self.m,self.pin,self.a,self.b,draws=100)
    def test_bound(self):
        b=panel.Balance(panel.queue(identity,[],1))
        self.assertEqual(necessary(b),384)
        for k in b.filled:b.filled[k]=64
        self.assertEqual(necessary(b),0)
        b.filled[list(STRATA)[0]]=53
        self.assertEqual(necessary(b),11)
        for k in list(STRATA)[-2:]:b.filled[k]=58
        self.assertEqual(necessary(b),12)
    def test_missing(self):
        for j,why in enumerate(('fallback','crash','unsupported','timeout','unresolved')):
            self.b[j].update(status=why)
        self.b.pop()
        out=self.score()
        self.assertFalse(out['rankable'])
        self.assertNotIn('pairs',out)
        report=out['coverage']['candidate']['groups']['All']
        self.assertEqual((report['full'],report['expected'],len(report['status'])),(90,96,7))
        self.assertEqual(report['status']['missing'],1)
        self.b.clear()
        self.assertFalse(self.score()['rankable'])
    def test_incomplete_still_rejects_invalid(self):
        a=self.b.pop();o=self.b[0]
        for kwargs in (dict(arm='mix'),dict(slot='?'),dict(public='x'),dict(receipt='bad'),dict(whole_ns=0),
                      dict(settled=0),dict(paid=-2),dict(panel='b'*64),dict(status='')):
            self.b[0]=dict(o,**kwargs)
            with self.assertRaises(ValueError):self.score()
        self.b[0]=o
        self.b.append(o)
        with self.assertRaises(ValueError):self.score()
    def test_joint(self):
        self.b[0].update(won=0,settled=0,paid=0,drink=9,whole_ns=2001)
        self.b[1].update(drink=2,discard=1,paid=27,whole_ns=2000)
        out=self.score();r=out['pairs']['All']
        self.assertEqual(r['over_20x_slots'],[self.a[0]['slot']])
        self.assertEqual((r['survivor_extra_drinks'],r['survivor_extra_discards'],r['survivor_paid_saved']),(1/95,1/95,3/95))
        self.assertEqual(out['pairs']['All']['lost'],1)
    def test_prefix(self):
        m=fixture(16).lock();a=results(m)
        b=[r for r in results(m,'trial')if r['slot']in panel.slots(8)]
        self.assertTrue(compare(m,self.pin,a,b,8,100)['rankable'])
        self.assertFalse(compare(m,self.pin,a,b,16,100)['rankable'])
    def test_no_common_survival(self):
        for r in self.b:r.update(won=0,settled=0)
        self.assertIsNone(self.score()['pairs']['Boss']['survivor_extra_drinks'])
    def test_rederive(self):
        import runpy
        other=runpy.run_path(str(ROOT/'experiments/outer-replay-0/rp_worlds.py'))['identity']
        for s in [0,1,999,100000,123456789,2**32-1]:self.assertEqual(remap(s),other(s))
if __name__=='__main__':unittest.main(verbosity=2)
