"""Common-start value fitting with the original REP-11A sampler and fixed dev panel."""
import argparse
import hashlib
import math
import os
import pickle
import random
import time

from scale import ARMS, CACHE, OLD_CACHE, MODELS, OUT, OLD, DEADLINE, read, save, assets
import learning
import numpy as np
import torch
import torch.nn.functional as F
from learning import natural, dev_panel, predict_panel, Value, packed

def read_rows(folder, only_dev=False):
    result = {"train": [], "dev": []}
    for p in sorted(folder.glob("*.pkl")):
        with p.open("rb") as stream:
            for r in pickle.load(stream):
                if not only_dev or r[1] == "dev":
                    result[r[1]].append(r)
    return result

def weight_hash(model):
    sha = hashlib.sha256()
    for v in model.state_dict().values():
        sha.update(v.detach().cpu().contiguous().numpy().tobytes())
    return sha.hexdigest()

def checkpoint_path(arm, tag):
    return MODELS / f"{arm}-{tag}.pt"

def store_state(path, state):
    tmp = path.with_suffix(".writing")
    torch.save(state, tmp)
    os.replace(tmp, path)

class Arm:
    def __init__(self, name, device):
        self.name = name
        self.rng = random.Random(1117)
        torch.manual_seed(1117)
        self.model = Value().to(device)
        self.initial = weight_hash(self.model)
        self.opt = torch.optim.AdamW(self.model.parameters(), lr=.001, weight_decay=.001)
        self.curves = []
        self.step = 0
        latest = checkpoint_path(name, "latest")
        if latest.exists():
            saved = torch.load(latest, map_location=device, weights_only=False)
            assert saved["arm"] == name and saved["initial"] == self.initial
            self.model.load_state_dict(saved["model"])
            self.opt.load_state_dict(saved["optimizer"])
            self.rng.setstate(saved["rng"])
            self.step = saved["step"]
            self.curves = saved["curves"]

    def block(self, nats, forks, panel, device):
        begin = time.time()
        losses = []
        for _ in range(256):
            items, labels = [], []
            for i in range(96):
                if self.name != "B-large" and i % 2:
                    row = self.rng.choice(forks)
                    s, y = self.rng.choice([(s,y) for s,y in row[7] if y is not None])
                else:
                    row = self.rng.choice(nats)
                    s, y = natural(row, self.rng), row[4]
                items.append((row[3], s))
                labels.append(y)
            logits = self.model(*packed(items, device))
            y = torch.tensor(labels, dtype=torch.float32, device=device)
            bce = F.binary_cross_entropy_with_logits(logits, y)
            self.opt.zero_grad()
            bce.backward()
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), 2)
            self.opt.step()
            losses.append(bce.detach().item())
        self.step += 256
        _, _, bn, bc = predict_panel(self.model, panel, device)
        score = (bn + bc) / 2
        improved = score < min((r["score"] for r in self.curves), default=math.inf)
        row = dict(arm=self.name, step=self.step, exposures=self.step*96, train_bce=float(np.mean(losses)),
                   dev_natural_bce=bn, dev_group_cf_bce=bc, score=score, seconds=time.time()-begin)
        self.curves.append(row)
        state = dict(arm=self.name, step=self.step, initial=self.initial, model=self.model.state_dict(),
                     optimizer=self.opt.state_dict(), rng=self.rng.getstate(), curves=self.curves)
        if improved:
            store_state(checkpoint_path(self.name, "best"), state)
        if self.step in (2048,4096,8192):
            store_state(checkpoint_path(self.name, str(self.step)), state)
        store_state(checkpoint_path(self.name, "latest"), state)
        save(OUT / (self.name+"-curve.json"), self.curves)
        print(row, flush=True)

def train(large):
    old = read_rows(OLD_CACHE)
    assert (len(old["train"]),len(old["dev"])) == (14336,2048)
    panel = dev_panel(old["dev"])
    rows = old["train"]
    if large:
        new = read_rows(CACHE)
        assert (len(new["train"]),len(new["dev"])) == (43008,6144)
        rows = rows + new["train"]
        del new
    nats = [r for r in rows if r[4] is not None]
    forks = [r for r in rows if any(y is not None for s,y in r[7])]
    device = "cuda"
    arms = [Arm(name,device) for name in (["C-large","B-large"] if large else ["C-small-long"])]
    while min(a.step for a in arms) < 8192 and time.time() < DEADLINE - 1200:
        for a in arms:
            if a.step == min(x.step for x in arms) and a.step < 8192:
                a.block(nats, forks, panel, device)

def model_from(path, device):
    model = Value().to(device)
    state = torch.load(path, map_location=device, weights_only=False)
    model.load_state_dict(state["model"])
    return model.eval()

def live_models(milestone=False):
    seal = read(OUT / "sealed.json")
    if milestone:
        seal = {f"{arm}@{step}":assets.entry(checkpoint_path(arm,str(step)))
                for arm in ARMS for step in (2048,4096,8192)}
    deployed = {"A":None}
    for arm, entry in seal.items():
        model = model_from(assets.verify(entry), "cpu")
        def score(request, model=model):
            family = learning.Family(request["cards"], request["maps"])
            states = [family.state(s) for s in request["states"]]
            family.finish()
            return int(np.argmax(learning.probability(model, [(family,s) for s in states], "cpu")))
        deployed[arm] = score
    return deployed

def seal():
    paths = {"11A-C":assets.verify(read(OLD/"model-index.json")["checkpoints"]["C/best"])}
    for arm in ARMS:
        curve = read(OUT/(arm+"-curve.json"))
        assert curve[-1]["step"] == 8192
        path = checkpoint_path(arm, "best")
        state = torch.load(path, map_location="cpu", weights_only=False)
        assert state["step"] == min(curve,key=lambda r:r["score"])["step"]
        paths[arm] = path
    save(OUT/"sealed.json", {k:assets.entry(p) for k,p in paths.items()})

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["small","large","seal"])
    mode = parser.parse_args().mode
    if mode == "seal":
        seal()
    else:
        train(mode == "large")
