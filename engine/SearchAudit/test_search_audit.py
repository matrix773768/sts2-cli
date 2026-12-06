"""Small regression checks for gate-only coverage and held-out selection."""
import unittest

from analysis_search import estimate
from candidates import CAPS, choose


def menu(count, ref, first=0):
    opts=[dict(actions=[20+i,0],end=dict(terminal=True,hp=i),reference=ref and i==0)
          for i in range(count)]
    result=dict(count=count,options=opts,prefixes=[],scores=list(range(count)),has_reference=ref)
    if ref: result["chosen"]=first
    return result


class SearchAuditTests(unittest.TestCase):
    def test_all_gate_blocked_d96_paths_are_kept(self):
        root=dict(id="fixture",tape=[91,0])
        choices,n=choose(root,[menu(20,False),menu(25,False),menu(30,False)])
        self.assertEqual(choices[0]["path"],[91])
        self.assertEqual(n["D96"]["kept"],20)
        self.assertEqual(n["D256"]["new"],5)
        self.assertEqual(n["D512"]["nested"],30)
        self.assertEqual(n["D256"]["kept"],CAPS["D256"])
        self.assertEqual(n["D512"]["kept"],CAPS["D512"])

    def test_normal_deployment_is_retained_and_deduplicated(self):
        root=dict(id="fixture",tape=[20,0])
        choices,n=choose(root,[menu(20,True),menu(25,True),menu(30,True)])
        self.assertEqual(choices[0]["must_deploy"],[20,0])
        self.assertEqual(n["D96"]["aliased"],1)
        self.assertEqual(n["D96"]["kept"],CAPS["D96"])

    def test_holdout_can_reject_positive_selection(self):
        cand=[dict(id="BASE",family="BASE"),dict(id="branch",family="D96")]
        group=lambda hp:[dict(candidate=c["id"],i=i,verified=True,fight=dict(entry=18,hp=h,win=True,potions=0))
                         for i in range(8) for c,h in zip(cand,hp,strict=True)]
        data=dict(results=dict(select=group([12,16]),holdout=group([15,13])),
                  has_reference=False,baseline_fallback=True,counts={"D96":{"raw":1}})
        all_,_=estimate(data,cand)
        gate=next(z for z in all_ if z["comp"]=="D_reference_only")
        self.assertEqual((gate["alternative"],gate["discovery"],gate["gain"]),("branch",4,-2))
        self.assertFalse(gate["op"])

    def test_unverified_candidate_does_not_change_reference_comparison(self):
        cand=[dict(id="BASE",family="BASE"),dict(id="branch",family="D96")]
        def group():
            return [dict(candidate=c["id"],i=i,verified=True,fight=dict(entry=18,hp=12,win=True,potions=0))
                    for i in range(8) for c in cand]
        holdout=group()
        holdout[-1]["verified"]=False
        data=dict(results=dict(select=group(),holdout=holdout),
                  has_reference=False,baseline_fallback=True,counts={"D96":{"raw":1}})
        all_,_=estimate(data,cand)
        gate=next(z for z in all_ if z["comp"]=="D_reference_only")
        self.assertEqual(gate["missing"],["branch"])
        self.assertNotIn("gain",gate)


if __name__ == "__main__":
    unittest.main()
