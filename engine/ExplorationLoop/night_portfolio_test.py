"""Check staged independence, causal decomposition and the frozen branch rule."""
import unittest
import numpy as np

from night_portfolio_diagnosis import decide,estimates
from night_portfolio_paths import JB,NAMES
from night_portfolio_trials import destination,request,retry_storage,scores


def fake():
    roots=[dict(id=str(i),seed=i,room="Elite",encounter="test",phase="middle",step=2,
               entry_teacher=JB,routes=[dict(id="anchor",endpoint={}),dict(id="alternative",endpoint={})])
           for i in (1,2)]
    select=np.full((2,5,64,8),1.,dtype=np.float64)
    hold=np.full((2,5,32,8),1.,dtype=np.float64)
    select[...,0]=50.
    hold[...,0]=50.
    select[1,1,:,0]=62.
    hold[1,1,:,0]=35.
    data=[(select.tolist(),hold.tolist()) for _ in roots]
    return roots,data


class PortfolioNightChecks(unittest.TestCase):
    def test_selects_on_a_and_keeps_actual_negative_held_gain(self):
        roots,data=fake()
        table,_,rows=estimates(roots,data,64)
        self.assertEqual(table["components"]["total"]["mean"],-15.)
        self.assertEqual(table["components"]["continuation"]["mean"],0.)
        self.assertEqual(table["components"]["tactics"]["mean"],-15.)
        self.assertTrue(all(r["select_teacher"][1]==NAMES[1] for r in rows))

    def test_branch_requires_both_same_C_comparisons(self):
        x=dict(by_C={"B":{"mean":.20},"E":{"mean":.30}},
               components={"tactics":{"mean":.12},"total":{"mean":.50}},
               battle={"P_tactics":{"deaths":1},"E_tactics":{"deaths":1}},roots=48)
        y=dict(components={"total":{"mean":.47}},battle={"P_tactics":{"deaths":1}})
        self.assertEqual(decide({"64":x,"32":y},{},{})["path"],"P")
        self.assertEqual(decide({"64":x,"32":y},{},{})["selection"],32)
        x["by_C"]["E"]["mean"]=.12
        self.assertEqual(decide({"64":x,"32":y},{},{})["path"],"E")
        self.assertEqual(decide({}, {}, {"native":"incorrect pre-draw boundary"})["path"],"STOP")

    def test_short_shard_names_keep_candidate_identity(self):
        root={"id":"deterministic-unit-test"}
        q=request("unit-test",root,{"id":"anchor"},JB,"B",[(0,19)])
        r=request("unit-test",root,{"id":"alternative"},JB,"B",[(0,19)])
        self.assertNotEqual(destination(q),destination(r))
        self.assertEqual(destination(q).parent,destination(r).parent)

    def test_windows_transient_storage_can_retry(self):
        from unittest.mock import patch
        calls=[]
        def attempt():
            calls.append(1)
            if len(calls)==1:
                failure=PermissionError("transient directory creation")
                failure.winerror=5
                raise failure
            return "saved"
        with patch("night_portfolio_trials.sleep"):
            self.assertEqual(retry_storage(attempt),"saved")
        self.assertEqual(len(calls),2)

    def test_verified_terminal_reuses_without_independent_samples(self):
        key=("root","A","terminal",JB)
        r=dict(id="root")
        c=dict(id="A",endpoint=dict(terminal=True,hp=71))
        label=(71,0,True,79,2,0,0,0)
        self.assertEqual(scores({key:{0:label}},r,c,"B",NAMES[1],[77,78]),[label,label])
        self.assertIsNone(scores({},r,c,"B",NAMES[1],[77,78]))


if __name__=="__main__":
    unittest.main()
