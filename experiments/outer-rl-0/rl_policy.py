"""Public-only residual categorical policy. No combat/query predictor is loaded."""
from functools import lru_cache
from hashlib import sha256
from math import log
import numpy as np
import torch
from torch import nn

KINDS = ("route", "card", "rest", "smith")
ROOMS = ("Monster", "Elite", "Boss", "RestSite", "Unknown", "Shop", "Treasure", "Ancient")
BUILD = 96
STATE = BUILD + 16 + len(ROOMS) * 2
OPTION = BUILD + 8 + len(ROOMS) * 2


@lru_cache(maxsize=8192)
def bucket(tag):
    return int.from_bytes(sha256(tag.encode()).digest()[:4], "little") % 72


def build(s):
    x = np.zeros(BUILD, np.float32)
    deck = s["deck"]
    for c in deck:
        x[bucket("card/" + c["kind"])] += .2
        x[72] += (c["level"] > 0) / 8
        for k, typ in enumerate(("Attack", "Skill", "Power", "Curse", "Status")):
            x[73+k] += (c["card_type"] == typ) / 12
        x[78] += max(0, c["damage"]) / 120
        x[79] += max(0, c["block"]) / 100
        x[80] += max(0, c["cost"]) / 30
    for name, _ in s["relics"]:
        x[bucket("relic/" + name)] += .35
    for potion in s["potions"]:
        x[bucket("potion/" + str(potion))] += .3
    x[81:89] = [s["hp"]/100, s["max"]/100, s["hp"]/max(1,s["max"]), s["gold"]/250,
                len(deck)/25, len(s["relics"])/8, len(s["potions"])/4, s["belt"]/4]
    return x


def map_features(nodes, roots):
    x = np.zeros(2 * len(ROOMS), np.float32)
    frontier = {i: 1/len(roots) for i in roots}
    for depth in range(5):
        later = {}
        for i, mass in frontier.items():
            _, room, edges = nodes[i]
            if room in ROOMS:
                x[(0 if depth == 0 else len(ROOMS)) + ROOMS.index(room)] += mass / (1 + depth)
            for target in edges:
                later[target] = later.get(target, 0) + mass / len(edges)
        frontier = later
    return x


def features(req):
    s, nodes, dec = req["public"], req["nodes"], req["decision"]
    options = dec["candidates"]
    base = [o["id"] for o in options].index(dec["base"])
    b = build(s)
    sc = np.zeros(16, np.float32)
    sc[:7] = [s["act"]-1, s["floor"]/32, (s["pos"] or [0,0])[1]/16,
              s["monster_visits"]/8, s["elite_visits"]/4, len(options)/12, len(s["moves"])/4]
    sc[7+KINDS.index(dec["kind"])] = 1
    state = np.concatenate((b,sc,map_features(nodes,s["moves"])))
    rows = []
    for i,o in enumerate(options):
        d = np.zeros(8, np.float32)
        d[0] = i == base
        d[1] = o["action"] == "ConfirmDeckSelection"
        projection = o["projection"]
        delta = build(projection)-b if projection else np.zeros_like(b)
        if projection:
            d[2:6] = [len(projection["deck"])-len(s["deck"]),
                      (projection["hp"]-s["hp"])/20,
                      sum(c["level"]>0 for c in projection["deck"])-sum(c["level"]>0 for c in s["deck"]),
                      (projection["gold"]-s["gold"])/25]
            d[6] = dec["kind"] == "card" and d[2] == 0
        roots = [] if o["node"] is None else [o["node"]]
        rows.append(np.concatenate((delta,d,map_features(nodes,roots))))
    return torch.from_numpy(state), torch.from_numpy(np.stack(rows)), base


class ActorCritic(nn.Module):
    def __init__(self):
        super().__init__()
        self.state = nn.Sequential(nn.Linear(STATE, 64), nn.Tanh())
        self.candidates = nn.Linear(OPTION, 64)
        self.actor = nn.Linear(64, 1)
        self.value = nn.Linear(64, 1)
        nn.init.zeros_(self.actor.weight)
        nn.init.zeros_(self.actor.bias)

    def forward(self, states, options, prior):
        h = self.state(states)
        residual = self.actor(torch.tanh(h.unsqueeze(1) + self.candidates(options))).squeeze(-1)
        return (prior.log()+residual).log_softmax(-1), self.value(h).squeeze(-1)


def prior(n, base):
    prob = torch.full((n,), .2/n)
    prob[base] += .8
    return prob


def public_request(raw):
    s = raw["public"]
    fields = ("act","floor","pos","moves","monster_visits","elite_visits","deck","hp","max","gold","relics","potions","belt")
    return dict(public={k:s[k] for k in fields}, nodes=raw["nodes"], decision=raw["decision"],
                legal=raw["legal"],mask=raw["mask"],step=raw["step"])


@torch.no_grad()
def decide(model, raw, seed, identity, mode):
    req = public_request(raw)
    dec = req["decision"]
    opts = dec["candidates"]
    ids = [o["id"] for o in opts]
    legal = [i for i in range(len(req["legal"])) if i != req["mask"]]
    assert len(set(ids)) == len(ids) and dec["base"] in ids
    assert all(i in legal and req["legal"][i]==o["action"] for i,o in zip(ids,opts))
    route_readout = mode=="route-residual" and dec["kind"]=="route"
    behavior = "greedy" if route_readout else "outside_scope" if mode=="route-residual" else mode
    cause = ("forced" if len(legal)==1 else "partial_menu" if ids!=legal else
             "missing_projection" if any(o["projection"] is None and dec["kind"]!="route"
                  and o["action"]!="ConfirmDeckSelection" for o in opts) else behavior)
    receipt = dict(step=req["step"],kind=dec["kind"],base=dec["base"],choice=dec["base"],
                   reason=cause,policy=identity,act=req["public"]["act"],seconds=0.)
    if cause not in ("sample","greedy"):
        return dec["base"],receipt
    s,o,base = features(req)
    lp,v = model(s[None],o[None],prior(len(ids),base)[None])
    prob = lp[0].double().softmax(-1).numpy()
    assert np.isfinite(prob).all() and torch.isfinite(v).all() and np.all(prob>0)
    uniform = (int.from_bytes(sha256(f"outer-rl-0/sample/{seed}/{req['step']}".encode()).digest()[:8],"big") >> 11) / 2**53
    i = min(len(ids)-1, int(np.searchsorted(prob.cumsum(),uniform,side="right"))) if cause=="sample" else int(prob.argmax())
    if route_readout:
        residual = lp[0] - prior(len(ids),base).log()
        best = int(residual.argmax())
        i = best if residual[best]-residual[base]>.10 else base
        receipt.update(deployment=mode,residual_margin=float(residual[best]-residual[base]))
    receipt.update(choice=ids[i],index=i,behavior_p=float(prob[i]) if cause=="sample" else 1.,
                   logp=log(float(prob[i])) if cause=="sample" else 0., old_v=float(v[0]),
                   probs=prob.tolist(),uniform=uniform if cause=="sample" else None)
    return ids[i],receipt
