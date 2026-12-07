"""Targeted registration, routing and matched tape checks."""
import unittest
from unittest.mock import patch

import numpy as np
import torch

from special_portfolio_data import picks, slot
from special_portfolio_eval import best, choose_weight
from special_portfolio_fit import BATCH, tape, training_quality
from special_portfolio_paths import ENCOUNTERS, JB


class ContractTests(unittest.TestCase):
    def test_archive_name_versions(self):
        old = {"path":"3b/trials/source/alternative/B/J-B/016.json.gz"}
        new = {"path":"3b/trials/source/b-B-0-016.json.gz"}
        self.assertEqual(slot(old),slot(new))
        self.assertEqual(slot(new),("source","alternative","B",JB,16))
        self.assertEqual(slot({"path":"3b/trials/source/e-entry-0-000.json.gz"})[1:3],("entrance","entry"))
        self.assertEqual(len(set(picks("id","role",64,4))),4)

    def test_one_exposure_per_epoch_per_source(self):
        train = {e:dict(groups=list(range(67)),natural=[{"tracks":[{"ids":[11,12]}]} for _ in range(80)])
                 for e in ENCOUNTERS}
        a = tape(train,np.random.default_rng(4))
        self.assertEqual(a,tape(train,np.random.default_rng(4)))
        for epoch in a:
            for e in ENCOUNTERS:
                subset=[b for b in epoch if b["enc"]==e]
                self.assertTrue(all(0<len(b["group"])<=BATCH for b in subset))
                self.assertEqual(sorted(j for b in subset for j in b["group"]),list(range(67)))
                self.assertEqual(sorted(j for b in subset for j,_,_ in b["natural"]),list(range(80)))

    def test_closed_routing(self):
        job=dict(room="Elite",enc=ENCOUNTERS[0])
        p=dict(arm="Specialist-12",base="base",weights={ENCOUNTERS[0]:"correct"})
        self.assertEqual(choose_weight(p,job),"correct")
        self.assertEqual(choose_weight(p,dict(job,room="Weak")),"base")
        with self.assertRaises(KeyError):
            choose_weight(p,dict(job,enc="UNKNOWN_ELITE"))

    def test_predeclared_whole_arm_selection(self):
        def point(gain,rescue,added):
            return dict(verified=256,expected=256,failures=[],metrics={"Hard":dict(gain=gain,counts=dict(rescue=rescue,added=added))})
        self.assertEqual(best({"1":point(1.,1,2),"2":point(.1,0,0),"8":point(.1,2,0)}),2)
        self.assertEqual(best({"2":point(0.,0,0),"4":point(-.1,1,0)}),0)

    def test_training_diagnostics_keep_each_natural_tail_once(self):
        g = [{"ids":[0,1],"labels":[[1.]*32,[2.]*32]} for _ in range(BATCH+3)]
        n = [(0,3.) for _ in range(BATCH+12)]
        with patch("special_portfolio_fit.model_values",side_effect=lambda model,data,ids,values:torch.zeros_like(values)):
            report = training_quality(None,{"groups":g},{"hp":torch.zeros(1)},n)
        self.assertEqual(report["N_count"],len(n))
        self.assertEqual(report["N_RMSE"],3.)


if __name__ == "__main__":
    unittest.main()
