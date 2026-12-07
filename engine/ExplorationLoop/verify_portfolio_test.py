import unittest

from route_portfolio_fit import public_panel
from special_portfolio_data import get
from verify_portfolio_battle import Router
from verify_portfolio_paths import ARMS, BOSS, ELITE, ENCOUNTERS, JB, NAMES, P5A, R0, R1, read
from verify_portfolio_source import enroll
from verify_portfolio_stats import summary


class ValidationContracts(unittest.TestCase):
    def test_balanced_full_roster_and_distinct_worlds(self):
        base={name:[dict(id=f"{group}-{i}",seed=group*300+i) for i in range(180)] for group,name in enumerate(ENCOUNTERS)}
        rows=enroll(base)
        self.assertEqual(rows,enroll({k:list(reversed(v)) for k,v in base.items()}))
        self.assertEqual(len(rows),2048)
        self.assertEqual(len({r["seed"] for r in rows}),2048)
        self.assertEqual([sum(r["seed"]//300 in indices for r in rows) for indices in (range(6),range(6,12))],[1024,1024])

    def test_no_partial_coverage_round(self):
        base={name:[dict(id=f"{e}:{i}",seed=e*10+i) for i in range(4)] for e,name in enumerate(ENCOUNTERS)}
        base[BOSS[0]]=base[BOSS[0]][:2]
        self.assertEqual(len(enroll(base)),24)

    def test_frozen_decision_and_ordinary_fallback(self):
        archived=read(P5A/"frozen-predictions.json")
        router=Router(get(archived["model"])["Hard"])
        e=public_panel()[0]
        result=router.choose(e["public"],e["encounter"],e["room"])
        self.assertEqual({a:NAMES[archived["panel"][0]["choices"][a]] for a in (R0,R1)},
                         {a:z["teacher"] for a,z in result.items()})
        self.assertTrue(all(x["teacher"]==JB for x in router.choose(None,None,"Weak").values()))

    def test_encounter_weights_and_death_paired_counts(self):
        rows=[]
        for i,(enc,hp,spec) in enumerate(((ELITE[0],0,2),(ELITE[0],4,3),(BOSS[0],4,4))):
            out={a:dict(hp=spec if a==R0 else hp,win=(spec if a==R0 else hp)>0,potions=0,signature=f"{i}/{a}") for a in ARMS}
            rows.append(dict(id=i,seed=i,hp=20,room="Elite" if enc in ELITE else "Boss",
                             encounter=enc,arms=out,choices={k:k for k in ARMS}))
        q=summary(rows,"encounter")["contrasts"][f"{R0} vs {JB}"]
        self.assertAlmostEqual(q["gain"]["mean"],.25)
        self.assertEqual([q["rescue"],q["added"],q["positive"],q["negative"],q["equal"]],[1,0,1,1,1])


if __name__=="__main__":
    unittest.main()
