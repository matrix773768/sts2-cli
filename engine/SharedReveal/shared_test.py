"""Regressions for public choice binding and the anchored R objective."""
import unittest
import torch

from shared_paths import OUT,read
from shared_fit import make_arrays,update
from shared_model import FEATURE_DIM,architecture,choice_cards,facts


class SharedTests(unittest.TestCase):
    def test_native_draw_fixture_requests_and_cost(self):
        s=read(OUT/"gate.json")["fixture"]
        for energy,v in s.items():
            costs={k:(x["paid"],x["payment_energy"],x["draw_request"]) for k,x in v["cards"].items()}
            n=int(energy)
            self.assertEqual(costs,{"Skim":(1,n-1,4),"ShrugItOff":(1,n-1,1),"BattleTrance":(0,n,3)})

    def test_potion_position_uses_compact_index(self):
        board=dict(hand=[],potions=["PowerPotion"],potion_slots=[1],enemies=[],energy=2,
                   phase="PlayerPlayPhase",choice=None,powers=[],relics=[],top=[],bottom=[],bag=[],discard=[],
                   hp=60,max_hp=80,block=0,round=1,turn=1,stars=0)
        a=dict(hand_slot=None,potion_slot=0,target=None,binding=dict(kind="potion",card=None,
               action="DrinkPotion { potion_slot: 0, target: None }"),preview=[None]*11,event="mechanism_rng")
        self.assertEqual(facts(board,a)[2]["name"],"PowerPotion")
        self.assertIsNone(facts(board,a)[2]["draw_request"])

    def test_choice_action_references_the_real_public_option(self):
        board={"choice":{"options":[["A",True,{"kind":"Bash"},None],["B",True,{"kind":"Anger"},None]]}}
        known=lambda binding:choice_cards(board,{"binding":{"action":binding}})
        self.assertEqual(known("CombatResolveChoice { option: Some(1) }"),[{"kind":"Anger"}])
        self.assertEqual(known("CombatResolveChoiceTakeFirst { count: 2 }"),[{"kind":"Bash"},{"kind":"Anger"}])

    def test_cross_boundary_uses_frozen_c_error(self):
        r=dict(feature=torch.zeros(1,FEATURE_DIM),r_hp=[80],r_mean=[70],d_scores=[52],d_mean=[50])
        h=architecture()
        o=torch.optim.AdamW(h.parameters(),lr=.0006)
        absolute,relative=update(h,o,make_arrays([r]),[0],True)
        self.assertAlmostEqual(absolute,(10/8)**2)
        self.assertAlmostEqual(relative,(8/8)**2)


if __name__=="__main__":unittest.main()
