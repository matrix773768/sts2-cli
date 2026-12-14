"""Small public-only regressions. No environment, game, ledger or policy files needed."""
import copy
import unittest

from os1_policy import cards,act
from os1_branch import Branch,features,arm,MODES


def request(step):
    deck=[dict(kind="A",level=0,card_type="Attack")]
    legal=["PickCardReward { Test }","PickCardReward { None }"]
    candidates=[dict(id=i,action=name,projection={"deck":deck+([] if i else deck)})
                for i,name in enumerate(legal)]
    return dict(step=step,mask=None,legal=legal,public=dict(deck=deck,act=1,floor=6,hp=50,max=80,
        relics=[["Test",1]],potions=["P1"],gold=0),decision=dict(kind="card",base=0,candidates=candidates))


class PublicTest(unittest.TestCase):
    def test_fallback(self):
        m=request(1)
        self.assertEqual(cards(m),([0,1],[("A",0),("-",0)]))
        malformed=[dict(m,mask=0),dict(m,legal=m["legal"]+["extra"]),dict(m,legal=["bad","bad"])]
        for field in ("kind","base","candidates"):
            x=copy.deepcopy(m)
            x["decision"][field]=dict(kind="event",base=8,candidates=[])[field]
            malformed.append(x)
        x=copy.deepcopy(m)
        x["decision"]["candidates"][0]["projection"]=None
        malformed.append(x)
        for v in malformed:
            self.assertIsNone(cards(v))
            self.assertEqual(act(v,dict(method="skip"))[0],v["decision"]["base"])

    def test_tie(self):
        for variant in ("full","additive","binary"):
            self.assertEqual(arm([0,0,0,0],variant,0),0)
            self.assertEqual(arm([0,0,0,.005],variant,.01),0)
        self.assertEqual(arm([0,2,3,1],"binary",0),3)
        self.assertEqual(arm([0,2,3,1],"full",0),2)

    def test_gate_replay(self):
        for i,code in enumerate(MODES):
            rule=dict(method="branch",rule=dict(method="skip"),level=2,variant="full",threshold=0.,
                      weights={"intercept":[int(j==i) for j in range(4)]})
            b=Branch(rule)
            for _ in range(2):
                self.assertEqual(b.decide(dict(request(1),mask=1))[0],0)
                self.assertIsNone(b.committed)
                self.assertEqual(b.decide(request(4))[0],int(code[0]))
                self.assertEqual(b.decide(request(5))[0],int(code[1]))
                self.assertEqual(b.decide(request(6))[0],int(code[1]))
                self.assertEqual((b.committed,b.at),(code,4))

    def test_features(self):
        for level in range(3):
            x=request(31)
            y=dict(x,seed=5,future=[1],clear2=0)
            self.assertEqual(features(x,1,level),features(y,1,level))
            self.assertEqual(features(x,1,level),features(request(82),1,level))


if __name__=="__main__":
    unittest.main()
