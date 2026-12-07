import unittest

from act_portfolio_build import SRC, edit
from act_portfolio_paths import JB, TEACHER_B
from act_portfolio_runtime import teacher_for
from act_portfolio_stats import bootstrap, costs, summary


class ActPortfolioTest(unittest.TestCase):
    def test_public_room_routes(self):
        for room in ("Elite","Boss"):
            self.assertEqual(teacher_for("A",room),JB)
            self.assertEqual(teacher_for("B-Hard",room),TEACHER_B)
        for room in ("Weak","Normal","Ordinary","Unknown",None):
            for arm in ("A","B-Hard"):
                self.assertEqual(teacher_for(arm,room),JB)

    def test_native_bridge_keeps_the_original_reward_and_search_calls(self):
        source=(SRC/"src/bin/collect.rs").read_text(encoding="utf8")
        patched=edit(source)
        for line in source.splitlines():
            if any(token in line for token in ("native=baseline","pending_choice","score_search","transition_limit")):
                self.assertIn(line,patched)
        self.assertIn('battle.choice.is_some()',patched)
        self.assertIn('act1_room:public_room,act1_entry:entry_step',patched)

    def test_pairing_all_assigned(self):
        a=[True,False,False,False,True]
        b=[False,True,True,False,True]
        q=bootstrap(a,b)
        self.assertEqual((q["n"],q["gained"],q["lost"],q["tied"],q["mean"]),(5,2,1,2,.2))
        self.assertEqual(bootstrap(a,a)["ci95"],[0.,0.])
        self.assertFalse(summary(None,None)["clear"])
        self.assertEqual(summary({"status":"EngineeringFailure","error":"execution"},None)["status"],"EngineeringFailure")

    def test_time_comparison_excludes_recovered_waves(self):
        def wave(a,b,recovered=False,complete=True):
            return {"complete":complete,"count":4,"wall":a+b+4,
                    "execution":{"A":{"wall":a,"count":4,"recovered":0},
                                 "B-Hard":{"wall":b,"count":4,"recovered":int(recovered)}},
                    "proof":{"A":{"wall":2},"B-Hard":{"wall":2}}}
        report=costs({"waves":[wave(1,1.5),wave(10,20,recovered=True),wave(10,20,complete=False)]})
        self.assertEqual(report["matched_seeds"],4)
        self.assertEqual(report["slowdown"],.5)
        self.assertEqual(report["each_arm"]["A"]["runs_per_s"],4.)


if __name__=="__main__":
    unittest.main()
