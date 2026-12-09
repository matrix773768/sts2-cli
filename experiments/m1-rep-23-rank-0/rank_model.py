"""One scalar scorer per public condition, with a shared build encoder."""
from copy import deepcopy
from itertools import combinations
import sys

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

from rank_job import REPO, open_pin, read

sys.path.insert(0, str(REPO/"engine/BuildValue"))
from bv_features import BuildBatch, CATS, RES_NUM
from model_bv import BuildEncoder, D

ARMS = ("Absolute", "Rank", "Delta")
CONDITIONS = ("N", "E", "M")
PAIRS = tuple(zip(*combinations(range(4), 2), strict=True))
FEATURES = ("hp", "max_hp", "hp_fraction", "gold", "belt", "ascension", "act",
            "ordinary_visits", "elite_visits", "hive", "underdocks", "weak_tier", "floor_in_act")
SCHEMA = "rep23-rank0-public-v1"


def context(public, hp):
    act = public["act"]
    if not (act in (1, 2) and public["ascension"] == 10 and 1 <= hp <= public["max"]):
        raise ValueError("Expected live Ironclad A10 Act I or Hive public context")
    weak_limit = 2 if act == 2 else 3
    if act == 2 and (public["region"], public.get("weak_limit")) != ("HIVE", weak_limit):
        raise ValueError("Expected the native Hive public input contract")
    maximum = public["max"]
    return [hp/100, maximum/100, hp/maximum, public["gold"]/250, public["belt"]/4,
            public["ascension"]/10, act/3, public["monster_visits"]/8, public["elite_visits"]/3,
            float(act == 2), float(public["region"] == "Underdocks"),
            float(public["monster_visits"] < weak_limit), (public["floor"] - 16*(act == 2))/16]


class Scalar(BuildEncoder):
    def __init__(self):
        super().__init__()
        self.context = nn.Sequential(nn.Linear(len(FEATURES)+len(CONDITIONS), D), nn.SiLU(), nn.Linear(D, D))
        self.reader_key = nn.Linear(D, D)
        self.reader_value = nn.Linear(D, D)
        self.fuse = nn.Sequential(nn.Linear(D*3+(2*D+1)*CATS+2*RES_NUM, 96),
                                  nn.LayerNorm(96), nn.SiLU(), nn.Linear(96, 48), nn.SiLU())
        self.score = nn.Linear(48, 1)
        self.register_buffer("conditions", torch.eye(len(CONDITIONS)), persistent=False)

    def forward(self, build, public):
        repeated = public[:, None, :].expand(-1, len(CONDITIONS), -1)
        flags = self.conditions.expand(len(public), -1, -1)
        q = self.context(torch.cat((repeated, flags), -1))
        scores = self.read_build(self.encode_build(build), self.encode_resources(build), q)
        return self.score(scores).squeeze(-1)


def initialized(seed):
    torch.manual_seed(seed)
    model = Scalar()
    source = read(REPO/"experiments/m1-rep-20-outer-1/model-sealed.json")["weights"]
    previous = torch.load(open_pin(source), map_location="cpu", weights_only=True)["state"]
    common = {k: v for k, v in previous.items() if k in model.state_dict()}
    assert all(model.state_dict()[k].shape == v.shape for k, v in common.items())
    missing, unexpected = model.load_state_dict(common, strict=False)
    assert not unexpected and all(k.startswith(("context.", "score.")) for k in missing)
    return {arm: deepcopy(model) for arm in ARMS}, dict(source=source, reused=sorted(common), fresh=missing)


def loss(arm, score, target):
    if arm == "Absolute":
        return ((score-target)/20).square().mean()
    change = score[..., PAIRS[0]] - score[..., PAIRS[1]]
    delta = target[..., PAIRS[0]] - target[..., PAIRS[1]]
    if arm == "Rank":
        return ((delta.abs()/20)*F.softplus(-delta.sign()*change)).mean()
    assert arm == "Delta"
    return ((change-delta)/20).square().mean()


class Panel:
    def __init__(self, path, device):
        with np.load(path, allow_pickle=False) as arrays:
            self.build = BuildBatch(tuple(torch.from_numpy(arrays[name]).to(device) for name in
                                          ("ids", "group", "tags", "nums", "rt", "rn", "res")))
            self.public = torch.from_numpy(arrays["context"]).to(device)
            self.actual = torch.from_numpy(arrays["context_actual"]).to(device)
            self.indices = torch.from_numpy(arrays["indices"]).long().to(device)
            self.target = torch.from_numpy(arrays["target"]).to(device)
            self.bxl = torch.from_numpy(arrays["bxl"]).long().to(device)

    def __len__(self):
        return len(self.bxl)

    def predict(self, model, rows, actual=False):
        selected = self.indices[rows].flatten()
        public = (self.actual if actual else self.public)[selected]
        pred = model(self.build.builds(selected), public)
        return pred.reshape(-1, 4, len(CONDITIONS)).transpose(1, 2)
