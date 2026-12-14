"""Local analytic tests with no access to simulation outcomes."""
import unittest
import numpy as np
from os0_analysis import per_root,side,summarize,effect


def mock(base,folds):
    r=dict(seed=1,choices=[{} for _ in folds[0]],base=base)
    width=len(folds[0][0])
    rows=[dict(fold=f,k=k,option=i,win=v,hp=10*v,potions=0,progress=v,cpu=1.)
          for f,fold in enumerate(folds) for i,vs in enumerate(fold) for k,v in enumerate(vs)]
    return per_root(r,rows,width,True)


def stats(rows):
    return summarize(rows,1,np.zeros((20,1),int))


class Contract(unittest.TestCase):
    def test_ties_and_singleton(self):
        self.assertEqual(side([0,0,0],2),2)
        self.assertEqual(side([1,2,2],0),1)
        rows=mock(1,[[[1]*4,[1]*4]]*2)
        self.assertEqual(stats(rows)["switch_only"],[None]*3)
        self.assertEqual(stats(rows)["conditional"],[0]*3)
        self.assertIsNone(stats(rows)["fold_corr"])

    def test_swap_and_choice_bias(self):
        lose=[0]*4
        win=[1]*4
        rows=mock(0,[[lose,win],[win,lose]])
        out=stats(rows)
        self.assertEqual(out["conditional"],[-.5]*3)
        self.assertEqual(out["switch_only"],[-1.]*3)
        self.assertEqual(out["selected_gain"],.5)
        self.assertEqual(out["switched"],1)
        self.assertEqual(out["direction"],0.)
        self.assertEqual(out["full_cost"],8)

    def test_complete_menu(self):
        rows=mock(0,[[[0]*4,[0]*4,[1]*4]]*2)
        out=stats(rows)
        self.assertEqual(out["conditional"],[1]*3)
        self.assertEqual(out["extra_vs_pair"],[1]*3)
        self.assertEqual(out["extra_wins_per_1000_full"],250.)
        self.assertEqual(out["cpu_cost"],12.)

    def test_nested_prefix(self):
        rows=mock(0,[[[0]*4+[1]*4,[1]*4+[0]*4]]*2)
        self.assertEqual([r["choice"] for r in rows],[1,1,0,0])
        self.assertEqual([r["gain"] for r in rows],[0,0,0,0])

    def test_no_incomplete(self):
        with self.assertRaises(AssertionError):
            mock(0,[[[1]*4,[0]*4],[[1]*4,[0]*3]])

    def test_clustered_switch_ratio(self):
        draws=np.array([[0,0],[0,1],[1,0],[1,1]])
        self.assertEqual(effect([0,0.5],draws,[0,0.5]),[1,1,1])
        np.testing.assert_allclose(effect([0,0.5],draws),[.25,.01875,.48125])

    def test_paired_switches(self):
        rows=mock(0,[[[0,1,0,0],[1,0,1,0]]]*2)
        out=stats(rows)
        self.assertEqual(out["same_nonbase"],1)
        self.assertEqual(out["paired_win_only"],.5)
        self.assertEqual(out["paired_loss_only"],.25)
        self.assertEqual(out["conditional"],[.25]*3)

    def test_cross_fit_never_uses_selection_score_for_payout(self):
        rows=mock(0,[[[0]*4,[0]*4,[1]*4],[[1]*4,[1]*4,[0]*4]])
        self.assertEqual(rows[0]["choice"],2)
        self.assertEqual(rows[0]["extra"],-1)
        self.assertEqual(rows[1]["choice"],0)
        self.assertEqual(stats(rows)["extra_vs_pair"],[-.5]*3)


if __name__=="__main__":
    unittest.main()
