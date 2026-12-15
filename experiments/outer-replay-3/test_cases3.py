"""Small positive and negative checks on the archived pilot. No native simulation."""
import unittest
from copy import deepcopy
from verify_results import fetch,owner,condition
from rp_features3 import metrics,structure,digest
from rp_select3 import blind,stable
from rp_transfer3 import vector,predict
from rp_learning3 import pairs


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info=fetch("pilotA/owners/R-1813446130.json.gz")
        cls.plan=fetch("pilotA/study.json")["plan"]
        cls.rows=cls.info["rows"]
        cls.test=cls.rows[0]["assay"]["rows"]

    def test_observation(self):
        row=self.rows[0]
        condition(self.test[0],row,"rp3-search-pilotA")
        for key,bad in [("actor",row["seed"]),("before","wrong"),("tag","rp3-confirm-pilotA")]:
            with self.assertRaises(AssertionError):
                condition(dict(self.test[0],**{key:bad}),row,"rp3-search-pilotA")

    def test_incomplete_second(self):
        sample=next(t for x in self.rows if x["assay"] for t in x["assay"]["rows"] if len(t["bouts"])==1)
        m=metrics([sample])
        self.assertIsNone(m["z2"])
        self.assertEqual(m["z12"],0)
        self.assertIsNone(m["hp_last"])
        self.assertIsNone(metrics([]))
        with self.assertRaises(AssertionError):
            metrics([sample,sample])
        with self.assertRaises(AssertionError):
            metrics([dict(sample,win=True)])
        self.assertIsNone(pairs([self.test[0]],[self.test[1]]))

    def test_blind(self):
        cap=self.plan["cap"]
        original=blind(self.rows,cap)
        altered=[dict(d,assay=object(),feedback=object(),source=None,origin=None) for d in self.rows]
        self.assertEqual(blind(altered,cap),original)
        self.assertTrue(blind(self.rows,cap)[0]["index"] in self.info["meta"]["stats"]["witness"])
        self.assertFalse(blind(self.rows,0))
        self.assertTrue(stable(dict(n=16,wins=1),dict(n=48,wins=5)))
        self.assertFalse(stable(dict(n=16,wins=0),dict(n=48,wins=5)))
        self.assertFalse(stable(dict(n=16,wins=1),dict(n=48,wins=4)))

    def test_reject_backdating(self):
        modified=deepcopy(self.info)
        t=next(d for d in modified["rows"] if (d["feedback"] or {}).get("changed_parent"))
        t["feedback"]["conditional_keys"].append(99999)
        with self.assertRaises(AssertionError):
            owner(modified,self.plan,"pilotA")

    def test_projection(self):
        row=self.rows[0]
        x=row["public"]
        self.assertEqual(structure(dict(x,hp=x["hp"]-1)),structure(x))
        self.assertNotEqual(digest(dict(x,hp=x["hp"]-1)),digest(x))
        self.assertNotEqual(structure(x),structure(self.rows[59]["public"]))
        self.assertNotEqual(structure(dict(x,tinker_history=["choice"])),structure(x))
        v=vector(row)
        self.assertIsNone(predict(v,[[(dict(v,enemy="OTHER"),1)]]))
        self.assertAlmostEqual(predict(v,[[(v,.4),(v,.4)],[(v,.8)]])["mechanism"],.6)


if __name__=="__main__":
    unittest.main()
