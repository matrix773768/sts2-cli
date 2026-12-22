"""Integrity, paired scoring and error-path tests with synthetic observations."""
from pathlib import Path
from hashlib import sha256
import tempfile
import unittest
import csv
import sys
ROOT=Path(__file__).resolve().parents[1]

def verify():
    for line in (ROOT/"SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h,file=line.split("  ",1)
        p=(ROOT/file).resolve()
        if not p.is_relative_to(ROOT) or sha256(p.read_bytes()).hexdigest()!=h:
            raise SystemExit(f"integrity mismatch: {file}")
    print("Manifest OK",flush=True)

if __name__=="__main__":
    verify()
import score

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=Path(t.name)
        self.roster=[[e,l,l] for e in ("e1","e2") for l in "IMVU"]
        self.values=[[e,c,s,a,"1" if a=="E" else "0"]
            for e,c,l in self.roster for s in score.SEEDS[:2] for a in score.ARMS]

    def get(self):
        for name,h,rr in [("r","env,case,layer",self.roster),
                          ("s","env,case,seed,arm,status",self.values)]:
            with (self.path/name).open("w",encoding="utf-8-sig",newline="") as f:
                w=csv.writer(f)
                w.writerow(h.split(","))
                w.writerows(rr)
        v=score.collect(self.path/"r",self.path/"s",(2,1,2))
        return score.summarize(v,2,200)

    def test_gates(self):
        r=self.get()
        self.assertTrue(r["numeric_gates_pass"])
        self.assertEqual(r["comparisons"]["primary"]["gained"],8)
        self.assertEqual(r["comparisons"]["primary"]["lower_bound_ci95_pp"],[100,100])
    def test_pairing(self):
        for z in self.values:
            if z[0]=="e2" and z[3] in ("E","D"):
                z[4]="1" if z[3]=="D" else "0"
        r=self.get()["comparisons"]["primary"]
        self.assertEqual(r["estimate_pp"],0)
        self.assertEqual(r["lower_bound_ci95_pp"],[-100,100])
        self.assertEqual(r["lost"],4)
    def test_equalseeds(self):
        for z in self.values:
            if z[2]==score.SEEDS[0] and z[3]=="E":
                z[4]="0"
        r=self.get()["comparisons"]["primary"]
        self.assertEqual(r["lower_bound_ci95_pp"],[50,50])
    def test_missing(self):
        self.values.pop()
        self.assertRaises(ValueError,self.get)
    def test_duplicate(self):
        self.values.append(self.values[0])
        self.assertRaises(ValueError,self.get)
    def test_unknown(self):
        self.values[0][4]="?"
        self.assertRaises(ValueError,self.get)
    def test_world(self):
        self.values[0][0]="e3"
        self.assertRaises(ValueError,self.get)
    def test_roster(self):
        self.roster[0][-1]="V"
        self.assertRaises(ValueError,self.get)
    def test_bounds(self):
        for z in self.values:
            if z[3] in ("E","D") and z[1]=="M":
                z[4]="U"
        v=self.get()["comparisons"]["primary"]
        self.assertEqual(v["bounds_pp"],[0,100])
        self.assertIsNone(v["estimate_pp"])
        self.assertFalse(v["pass"])
    def test_guard(self):
        for z in self.values:
            if z[1]=="U" and z[3] in ("E","B"):
                z[4]="1" if z[3]=="B" else "0"
        r=self.get()
        self.assertTrue(r["comparisons"]["primary"]["pass"])
        self.assertFalse(r["numeric_gates_pass"])
    def test_order(self):
        u=self.get()
        self.values.reverse()
        self.roster.reverse()
        self.assertEqual(self.get(),u)
    def test_tier_sizes(self):
        self.assertEqual([a*b*4 for a,b,_ in score.TIERS.values()],[1536,4096,12288,24576])

if __name__=="__main__":
    unittest.main(verbosity=2)
