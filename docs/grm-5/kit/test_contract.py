"""Engineering examples only. Independent of GRM-4 and forbidden in formal data."""
from itertools import combinations
from fractions import Fraction
from hashlib import sha256
from copy import deepcopy
import unittest
from pathlib import Path
import json
from check_pairs import score

# Aligned to the fixed-hit subset. Each pair differs only in hidden base magnitudes.
BASE=((12,1),(5,2),(3,3))
CHANGE=((12,1),(5,2),(2,3))
STABLE=((12,1),(4,2),(3,3))
def damage(cards,strength):
    return [(n+strength)*hits for n,hits in cards]
def gain(cards):
    return max(damage(cards,2))-max(damage(cards,0))
def answers():
    return [gain(c) for c in (BASE,CHANGE,BASE,STABLE)]

def inputs():
    seen=dict(goal="damage",reduction="difference_of_optima",energy=1,
              strength=[0,2],slots=[1,2,3],hits=[1,2,3])
    key=sha256(json.dumps(seen,sort_keys=True).encode()).hexdigest()
    y=answers()
    plan=dict(arm="demo",budget=4,seeds=[17],groups=[
        dict(id="pilot",category="amount",family="power",change=y[:2],stable=y[2:])])
    records=[dict(id="pilot",seed=17,arm="demo",budget=4,pair=p,side=i%2,visible=key,
                  status="ok",calls=3,answer=y[i])
             for i,p in enumerate(("change","change","stable","stable"))]
    return plan,records

class Tests(unittest.TestCase):
    def test_objective_and_transfer(self):
        self.assertEqual(answers(),[3,2,3,3])
        self.assertEqual(max(b-a for a,b in zip(damage(BASE,0),damage(BASE,2))),6)
        self.assertEqual(min(s for s in range(8) if max(damage(BASE,s))>=15),2)
        p=[max(damage(c,2))>=15 for c in combinations(BASE,2)]
        self.assertEqual(Fraction(sum(p),len(p)),Fraction(2,3))
    def test_action_not_only_amount(self):
        # In a black box, the same base 4 and two versus five requests change the answer.
        self.assertEqual([gain([(4,k)]) for k in (2,5)],[4,10])
    def test_response(self):
        # Synthetic branch: same records except a hidden 'active' fact.
        def change(active,enemy_hp):
            return min(enemy_hp,5+3*int(active))-min(enemy_hp,5)
        self.assertEqual([change(a,h) for h in (8,4) for a in (False,True)],[0,3,0,0])
    def test_score(self):
        p,r=inputs()
        self.assertEqual(score(p,r)["all4_lo"],1)
        r[0]["status"]="unresolved"
        self.assertEqual([score(p,r)[i] for i in ("all4_lo","all4_hi")],[0,1])
        r[1]["status"]="failed"
        self.assertEqual(score(p,r)["all4_hi"],0)
    def test_reject(self):
        p,r=inputs()
        for data in (r[:-1],r+[r[0]],[dict(v,calls=0) for v in r]):
            with self.assertRaises(ValueError): score(p,data)
        for field,val in (("calls",5),("visible","leak"),("arm","other"),("side",7)):
            other=deepcopy(r)
            other[0][field]=val
            with self.assertRaises(ValueError): score(p,other)
    def test_saved_files(self):
        expected,rs=inputs()
        folder=Path(__file__).resolve().parent
        self.assertEqual(json.loads((folder/"fixture.json").read_text()),expected)
        self.assertEqual([json.loads(l) for l in (folder/"fixture.jsonl").read_text().splitlines()],rs)
    def test_macro(self):
        p,r=inputs()
        for name,cat,fam in [("x","amount","power"),("y","amount","other"),("z","b","power")]:
            p["groups"].append(dict(p["groups"][0],id=name,category=cat,family=fam))
            r.extend(dict(v,id=name,status="failed") for v in r[:4])
        self.assertEqual(score(p,r)["all4_lo"],.125)

if __name__=="__main__":
    unittest.main(verbosity=2)
