import copy
import unittest

import numpy as np

from route_portfolio_eval import outcomes
from route_portfolio_features import vector
from route_portfolio_fit import actions,folds,inner,public_panel,r0
from route_portfolio_paths import ENCOUNTERS,NAMES


class RouterContract(unittest.TestCase):
    def test_real_public_fixture_ignores_nonpublic_fields(self):
        e=public_panel()[0]
        original=e["public"]
        counterfactual=copy.deepcopy(original)
        counterfactual["rng"]=[912,72]
        counterfactual["source_seed"]=110107
        counterfactual["board"]["draw_order"]=[1,8,0]
        counterfactual["board"]["future_hand"]=[0,3]
        self.assertTrue(np.array_equal(vector(original,e["encounter"],ENCOUNTERS,True),
                                       vector(counterfactual,e["encounter"],ENCOUNTERS,True)))
        counterfactual["board"]["hp"]-=1
        self.assertFalse(np.array_equal(vector(original,e["encounter"],ENCOUNTERS,True),
                                        vector(counterfactual,e["encounter"],ENCOUNTERS,True)))

    def test_nested_folds_do_not_reuse_sources(self):
        rows=[dict(seed=i,encounter=ENCOUNTERS[i%12]) for i in range(240)]
        membership=folds(rows)
        for k in range(4):
            train=np.flatnonzero(membership!=k)
            a,b=inner(rows,train)
            self.assertEqual(set(a)|set(b),set(train))
            self.assertFalse(set(a)&set(b))
            self.assertTrue((set(a)|set(b)).isdisjoint(np.flatnonzero(membership==k)))

    def test_research_routes_same_selection_on_both_folds(self):
        panel=[dict(encounter=ENCOUNTERS[0],choices={"learned":2})]
        h=np.zeros((1,5,2,100))
        h[0,1,0]=50
        h[0,1,1]=11
        h[0,2,0]=18
        h[0,2,1]=60
        value,_,route=outcomes(h,h,panel,{ENCOUNTERS[0]:NAMES[0]})
        self.assertEqual(route["learned"].tolist(),[[2,2]])
        self.assertEqual(route["K64"].tolist(),[[2,1]])
        self.assertEqual(value["K64"].mean(axis=2).tolist(),[[18,11]])

    def test_argmax_and_rare_encounter(self):
        v=np.array([[0.,0.,-1,0],[.5,0,0,0],[0,1.5,1.5,0]])
        self.assertEqual(actions(v).tolist(),[0,1,2])
        self.assertEqual(actions(v,.5).tolist(),[0,0,2])
        self.assertEqual(actions(v,None).tolist(),[0,0,0])
        fitted=r0(np.array(["rare","more","more","more","more","more","more"]),np.ones((7,4)))
        self.assertNotIn("rare",fitted["encounters"])


if __name__=="__main__":
    unittest.main()
