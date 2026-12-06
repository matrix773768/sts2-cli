"""Targeted regressions for the conditional selection and decomposition."""
import unittest
import numpy as np

from scale_portfolio_ledger import phase_actions
from scale_portfolio_paths import NAMES
from scale_portfolio_stats import Design, adaptive, components, evaluate, signal
from scale_portfolio_tactics import first_difference


def registry(encounters):
    return [dict(id=str(i),seed=i,hp=70,room="Elite",encounter=e) for i,e in enumerate(encounters)]


class PortfolioScaleMetrics(unittest.TestCase):
    def test_heldout_selection_can_be_negative(self):
        roots=registry(["E1","E1"])
        h=np.zeros((2,5,2,100))
        h[:,0]=50
        h[:,1,0]=60
        h[:,1,1]=40
        result,_=evaluate(h,np.zeros_like(h),np.ones_like(h),roots,
            dict(historical_global=NAMES[0],historical_five_map={"E1":NAMES[0]},historical_full_map={}))
        k=result["doses"]["100"]
        self.assertEqual(k["A_to_B"]["gain"]["mean"],-10.)
        self.assertEqual(k["B_to_A"]["gain"]["mean"],0.)
        self.assertEqual(k["symmetric"]["gain"]["mean"],-5.)
        self.assertEqual(k["within_fold_optimism"]["mean"],10.)
        self.assertEqual(result["direct"]["100-32"]["gain"]["mean"],0.)

    def test_early_stop_ignores_future_suffix(self):
        h=np.zeros((2,5,2,100))
        h[:,0]=60
        h[:,1]=50
        h[:,1,:,32:]=100
        selected,consumed=adaptive(h)
        np.testing.assert_array_equal(selected,np.zeros((2,2)))
        np.testing.assert_array_equal(consumed,np.full((2,2),32))
        self.assertTrue((h.mean(axis=-1).argmax(axis=1)==1).all())

    def test_ambiguous_prefix_extends_then_stops(self):
        h=np.zeros((1,5,2,100))
        h[:,0]=50
        h[:,1]=30
        h[:,1,:,:32:2]=30
        h[:,1,:,1:32:2]=70
        pick,size=adaptive(h)
        np.testing.assert_array_equal(pick,np.zeros((1,2)))
        np.testing.assert_array_equal(size,np.full((1,2),64))

    def test_decomposition_cross_root_exclusion(self):
        des=Design(registry(["E1","E1","E2","E2"]),n=128,seed=31)
        truths=np.array([3.,5.,-1.,1.])
        diffs=np.repeat(truths[:,None,None],20,axis=1).reshape(4,10,2)
        out=components(diffs,des)
        self.assertEqual([out[k]["mean"] for k in ("Q","G","B","W")],[9.,3.5,3.5,2.])
        self.assertEqual(out["encounter_means"]["E2"][NAMES[0]+"|"+NAMES[1]][2],-1.)
        self.assertLess(out["valid_bootstrap"],128)

    def test_balanced_encounter_weight_when_counts_differ(self):
        des=Design(registry(["E1","E1","E2","E2","E2","E2"]),n=64)
        self.assertEqual(des.mean(np.array([1.,1.,3.,3.,3.,3.])),2.)

    def test_keeps_signed_cross_estimate(self):
        des=Design(registry(["E","E"]),n=64)
        means=np.zeros((2,5,2))
        means[:,0,0]=1.
        means[:,0,1]=-1.
        result,_=signal(means,des)
        row=result["models"][NAMES[0]+"|"+NAMES[1]]
        self.assertEqual(row["real_hp2"]["mean"],-1.)
        self.assertEqual(row["noise_hp2"]["mean"],2.)

    def test_tape_boundaries_and_first_different_action(self):
        tape=tuple("abcdef")
        self.assertEqual(phase_actions(tape,(1,3,4)),(("a","b","c","d"),("e",),("f",)))
        self.assertEqual(first_difference(tape,tuple("abxde")),2)
        self.assertEqual(first_difference(tape,tuple("ab")),2)


if __name__=="__main__":
    unittest.main()
