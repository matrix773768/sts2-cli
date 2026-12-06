"""Check half-split semantics and constant terminal slots independently."""
import unittest

from large_analysis import retained_pick
from large_metrics import summarize
from large_roster import quotas


def example(left, right, pre=(0.,0.), zero=False):
    return dict(seed=11,room="Ordinary",mode="competitive",axes=[0]*5,redundant=False,gap=0.,
                payoffs=[left,right],variable=[not zero,True],executions=[1 if zero else 8,8],
                wins=[[x>0 for x in left],[x>0 for x in right]],suffix_C=0,
                scores={"J-B":[4.,4.],"production":pre,"after":[4.,4.]})


class K16Metrics(unittest.TestCase):
    def test_room_quota(self):
        self.assertEqual(quotas(2048),dict(Ordinary=410,Elite=819,Boss=819))

    def test_first_half_picks_and_only_second_half_estimates(self):
        data=summarize([example([4]*8,[6]*4+[3]*4)])
        self.assertEqual(data["half_delta_rmse"],3.)
        self.assertEqual(data["first_half_picks_alt"],1)
        self.assertEqual(data["half_hold_gain"],-1.)
        self.assertEqual(data["half_direction_agree"],0)
        self.assertEqual(data["alt_better"],1)

    def test_deterministic_terminal_slots_count_once(self):
        data=summarize([example([0]*8,[2]*8,pre=(0.,2.),zero=True)])
        self.assertEqual(data["executed"],9)
        self.assertEqual(data["nominal"],16)
        self.assertEqual(data["prediction"]["production"]["abs_C"],1)
        self.assertEqual(data["prediction"]["production"]["rescue"],8)
        self.assertEqual(data["expected_se_8"],0.)

    def test_nonzero_label_uses_strict_order(self):
        data=summarize([example([2]*8,[4]*8,pre=(3.,3.))])
        self.assertEqual(data["prediction"]["production"]["nonzero"],1)
        self.assertEqual(data["prediction"]["production"]["agree"],0)
        self.assertEqual(data["prediction"]["production"]["changed"],0)

    def test_pair_selector_uses_native_death_gate_and_tie_order(self):
        death={"terminal":True,"hp":0}
        live={"terminal":False,"hp":1}
        self.assertEqual(retained_pick([0.,-3.],[death,live],[0,1]),1)
        self.assertEqual(retained_pick([1.,1.],[live,live],[1,0]),1)


if __name__=="__main__":
    unittest.main()
