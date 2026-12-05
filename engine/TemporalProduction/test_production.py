"""Small regressions for public ordering and MC aliases."""
import hashlib
import unittest

import orjson
from prod_paths import split
from selection import choose


def digest(v):
    return hashlib.sha256(orjson.dumps(v, option=orjson.OPT_SORT_KEYS)).hexdigest()


def c(hp, enemy, power=()):
    return dict(hp=hp, block=0, energy=0, stars=0, gold=7, hand=[], top=[], bottom=[],
                exhaust=[], potions=[], relics=[], powers=list(power), phase="PlayerTurnStart",
                choice=None, terminal=None, bag=[], enemies=[dict(hp=enemy, block=0, kind="Boss",
                    intent="Attack", previous_intent="Buff", visible_intents=["Attack"],
                    consecutive=1, powers=[], attack=[9,1])])


class SelectionTests(unittest.TestCase):
    def test_distinct_public_C_and_repeat_natural_alias(self):
        states = [c(40,30), c(40,30), c(40,31), c(36,14), c(40,30,["Strength"])]
        choices = [dict(actions=[i], end=b, rank=i, reference=i==0) for i,b in enumerate(states)]
        logs = [(dict(step=0, options=choices, has_reference=True, chosen=0,
                      temp2a_public_root={}, stats={}), [31.,30.99,30.9,29.,28.])]*2
        groups, stats = choose(4277000123,18,logs,[0],digest)
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]["choices"][1]["index"],2)
        self.assertEqual({x["index"] for x in groups[0]["choices"]},{0,2,3,4})
        self.assertEqual(stats["matching_public_candidate"],1)
        self.assertEqual(stats["reused_natural_C"],1)

    def test_missing_reference_and_terminal_not_eligible(self):
        b = c(16,30)
        options = [dict(actions=[0],end=dict(hp=12,terminal=True))]
        logs = [(dict(step=2,options=options,has_reference=False,score_only=0),[12.]),
                (dict(step=2,options=options,has_reference=True,chosen=0),[12.])]
        groups, stats = choose(4277000123,18,logs,[2,1,0],digest)
        self.assertFalse(groups)
        self.assertEqual(stats,dict(menus=2,no_reference=1,terminal_deployment=1))

    def test_original_fitted_worlds_stay_train(self):
        from prod_paths import TRAIN, FRESH
        self.assertEqual({split(w) for w in range(TRAIN[0],sum(TRAIN))},{"train"})
        self.assertEqual({split(w) for w in range(FRESH[0],FRESH[0]+256)},{"train","holdout"})


if __name__ == "__main__":
    unittest.main()
