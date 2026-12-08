"""OV64 shared candidate evaluator and independently masked objectives."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from ov_paths import OUT, open_pin, read
from ov_features import MAP_DEPTH, MAP_WIDTH, query_lock

D = 64
TASKS = ("survival", "resources", "growth", "floors", "boss_progress", "real_win")
FIELD_GROUPS = (slice(0, 3), slice(6, 18), None, slice(3, 4), slice(4, 5), slice(5, 6))
OFFSET = {"original": "state", "projected": "state", "future": "state", "graph": "graphs"}
INPUT_KEYS = ("original", "projected", "graph", "kind", "action", "phase", "boss", "scalars")


def abilities(bv):
    scale = bv.new_tensor([1, 20, 100])
    return bv / scale


class OV64(nn.Module):
    def __init__(self, build_dim):
        super().__init__()
        self.build = nn.Sequential(nn.LayerNorm(build_dim), nn.Linear(build_dim, D), nn.SiLU())
        self.node = nn.Sequential(nn.Linear(MAP_WIDTH, 20), nn.SiLU(), nn.Linear(20, 16))
        self.map = nn.Sequential(nn.Linear(MAP_DEPTH * 16, D), nn.SiLU(), nn.Linear(D, 24))
        self.tokens = nn.Embedding(4096, 12, padding_idx=0)
        self.kinds = nn.Embedding(5, 6)
        self.bv_query = nn.Embedding(len(query_lock()), 16)
        self.time = nn.Embedding(3, 8)
        self.summary = nn.Sequential(nn.Linear(2*D+24+3*12+6+18+2*5*6+5*16, 96), nn.LayerNorm(96),
                                     nn.SiLU(), nn.Linear(96, D), nn.LayerNorm(D), nn.SiLU())
        self.outcomes = nn.Linear(D, 18)
        self.growth = nn.Sequential(nn.Linear(D+16+8+3, D), nn.SiLU(), nn.Linear(D, 2))

    def forward(self, pre, post, graph, kind, action, phase, boss, scalars, bv0, bv1, query):
        n = len(pre)
        topology = self.map(self.node(graph).flatten(1))
        tokens = self.tokens(torch.stack((action, phase, boss), -1)).flatten(1)
        encounter = self.bv_query(query)
        bv0, bv1 = abilities(bv0), abilities(bv1)
        context = self.summary(torch.cat((self.build(pre), self.build(post), topology, tokens, self.kinds(kind),
                                          scalars, bv0.flatten(1), bv1.flatten(1), encounter.flatten(1)), -1))
        raw = self.outcomes(context)
        ordinary = torch.cat((raw[:, :6], raw[:, 6:] + scalars[:, -4:].repeat(1, 3)), -1)
        horizons = self.time.weight[None, :, None].expand(n, -1, 5, -1)
        keys = encounter[:, None].expand(-1, 3, -1, -1)
        previous = bv0[:, None, :, 0, :].expand(-1, 3, -1, -1)
        grow = self.growth(torch.cat((context[:, None, None].expand(-1, 3, 5, -1), keys, horizons, previous), -1))
        return ordinary, grow


def readout(model_out):
    ordinary, growth = model_out
    return torch.cat((ordinary[:, :6].sigmoid(), ordinary[:, 6:]), -1), growth


class Panel:
    def __init__(self, role, device, *, metadata=False):
        self.manifest = read(OUT / f"labels-{role}.json")
        assert tuple(map(tuple, self.manifest["query_panel"])) == query_lock()
        self.metadata = []
        blocks = {}
        sizes = {"state": 0, "graphs": 0}
        for shard in self.manifest["index"]:
            with np.load(open_pin(shard["tensors"]), allow_pickle=False) as a:
                for name in a.files:
                    arr = a[name]
                    if name in OFFSET:
                        arr = np.where(arr < 0, arr, arr + sizes[OFFSET[name]])
                    blocks.setdefault(name, []).append(arr)
                sizes["state"] += len(a["state"])
                sizes["graphs"] += len(a["graphs"])
            if metadata:
                self.metadata.extend(read(open_pin(shard["records"])))
        self.data = {name: torch.from_numpy(np.concatenate(parts)).to(device) for name, parts in blocks.items()}
        self.device = device
        self.rows = len(self.data["y"])
        self.build_dim = self.data["state"].shape[-1]
        assert not metadata or self.rows == len(self.metadata)

    def inputs(self, ix):
        d = self.data
        old, new, route, *scope = [d[key][ix] for key in INPUT_KEYS]
        return (d["state"][old], d["state"][new], d["graphs"][route], *scope,
                d["bv"][old], d["bv"][new], d["query"][old].long())

    def targets(self, ix):
        d = self.data
        old = d["original"][ix]
        new = d["future"][ix]
        present = new >= 0
        future = new.clamp_min(0)
        equal = d["query"][old][:, None, :, None] == d["query"][future][:, :, None, :]
        eligible = equal.any(-1) & present.unsqueeze(-1)
        _, k, n = eligible.shape
        which = equal.long().argmax(-1)
        full = d["bv"][future][..., 0, :].gather(2, which[..., None].expand(-1, k, n, 3))
        ref = d["bv"][old][:, None, :, 0, :]
        g = (full - ref)[..., [0, 2]] / full.new_tensor([1., 20.])
        g = torch.where(eligible.unsqueeze(-1), g, 0.)
        return d["y"][ix], d["mask"][ix], g, eligible


def objective(prediction, expected):
    raw, growth = prediction
    y, y_mask, g, g_mask = expected
    loss_prob = F.binary_cross_entropy_with_logits(raw[:, :6], y[:, :6], reduction="none")
    regression = (torch.cat((raw[:, :6].sigmoid(), raw[:, 6:]), -1) - y).square()
    loss = torch.cat((loss_prob[:, :3], regression[:, 3:5], loss_prob[:, 5:6], regression[:, 6:]), -1)
    gs = (growth - g).square().sum(-1)
    numerators = []
    denominators = []
    for group in FIELD_GROUPS:
        if group is None:
            numerators.append((gs * g_mask).sum())
            denominators.append(2*g_mask.sum())
        else:
            numerators.append((loss[:, group] * y_mask[:, group]).sum())
            denominators.append(y_mask[:, group].sum())
    return torch.stack(numerators), torch.stack(denominators)


def metric(sums, counts):
    return sums / counts.clamp_min(1)
