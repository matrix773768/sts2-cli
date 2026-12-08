"""Research inference entry with strict public query validation."""
from argparse import ArgumentParser
import json
from pathlib import Path

import torch

from bv_paths import OUT, open_pin, read
from bv_features import Codec
from enemy_features import registry
from model_bv import BV64, derived


class Predictor:
    def __init__(self,device="cpu"):
        self.device=device
        seal=read(OUT/"model-sealed.json")
        weights=torch.load(open_pin(seal["weights"]),map_location="cpu",weights_only=True)
        assert weights["step"]==seal["best"] and weights["policy"]==seal["policy"]
        self.model=BV64().to(device)
        self.model.load_state_dict(weights["state"],strict=True)
        self.model.eval()

    @staticmethod
    def resolve(public,enc,h):
        if public["act"]!=1 or public["ascension"]!=10 or public["region"] not in ("Overgrowth","Underdocks"):
            raise ValueError("Only public Ironclad A10 Act-I contexts are supported")
        if not isinstance(h,int) or isinstance(h,bool) or not 1<=h<=public["max"]:
            raise ValueError("HP must be an integer in the actual max-HP interval")
        info=registry().get(enc)
        if info is None or info["region"].lower()!=public["region"].lower():
            raise ValueError("The encounter is outside the public region")
        tier=info["tier"]
        if tier=="Boss" and enc!=public["boss"]:
            raise ValueError("Boss Query must match the public map Boss")
        if tier in ("Weak","Normal") and (tier=="Weak")!=(public["monster_visits"]<3):
            raise ValueError("Ordinary Query must match the native encounter tier")
        return {"Weak":"ordinary","Normal":"ordinary","Elite":"elite","Boss":"boss"}[tier]

    @torch.inference_mode()
    def score(self,public,requests):
        if not requests:
            return []
        codec=Codec()
        construction=codec.add_build(public)
        for q in requests:
            enc,h=q["encounter"],q["hp"]
            codec.add_query(public,enc,"public",h,self.resolve(public,enc,h))
        packed=codec.arrays(self.device)
        build=packed.builds(torch.tensor([construction],device=self.device))
        query=packed.queries(torch.arange(len(requests),device=self.device))
        result=self.model.multi(build,tuple(x.unsqueeze(0) for x in query))[0]
        hp=torch.tensor([q["hp"] for q in requests],device=self.device)
        death,loss,value=derived(result,hp)
        return [dict(**q,death_probability=float(z),surviving_net_loss=float(l),expected_terminal_hp=float(y))
                for q,z,l,y in zip(requests,death,loss,value,strict=True)]


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("input",type=Path,help="JSON {public: state, queries: [{encounter, hp}]}")
    args=cli.parse_args()
    torch.set_num_threads(1)
    obj=json.loads(args.input.read_bytes())
    print(json.dumps(Predictor().score(obj["public"],obj["queries"]),ensure_ascii=False))
