"""Read-only inference for a public native menu and its legal projections."""
from argparse import ArgumentParser
from pathlib import Path
import json

import numpy as np
import torch

from ov_paths import OUT, POLICY, open_pin, read, sha
from ov_features import FrozenBV, HORIZONS, KIND, RESOURCE_SCALE, candidate_input
from ov_model import OV64, readout
from ov_labels import FeatureRows


@torch.inference_mode()
def evaluate(model, bv, public, nodes, options, kind, behavior, floor, total):
    if kind not in KIND or behavior not in (0, 20, 50) or not 0 <= floor <= total or total <= 0:
        raise ValueError("Unsupported public menu, continuation, or Act-I boundary")
    if len({o["id"] for o in options}) != len(options):
        raise ValueError("Each native menu id must be unique")
    bank = FeatureRows(bv)
    for item in options:
        if item.get("node") is not None and (kind != "route" or item["node"] not in public["moves"]):
            raise ValueError("Map candidate outside the public outgoing menu")
        values = candidate_input(public, nodes, item, behavior, kind, floor, total)
        target = np.zeros(18, np.float32), np.zeros(18, bool), [None]*3
        if not bank.add(values, target, dict(seed=0)):
            raise ValueError("Candidate projection has no legal frozen BV64 Query panel")
    if not options:
        return []
    d, _ = bank.tensor()
    old, new, route = (d[k] for k in ("original", "projected", "graph"))
    inputs = (d["state"][old], d["state"][new], d["graphs"][route],
              *(d[k] for k in ("kind", "action", "phase", "boss", "scalars")),
              d["bv"][old], d["bv"][new], d["query"][old].astype(np.int64))
    device = next(model.parameters()).device
    pred, grow = readout(model(*(torch.from_numpy(x).to(device) for x in inputs)))
    x, g = pred.cpu().numpy(), grow.cpu().numpy()
    rows = []
    for i, item in enumerate(options):
        result = dict(id=item["id"], action=item["action"], real_boss_win=float(x[i,5]),
                      remaining_floors=float(x[i,3]*total), terminal_boss_progress=float(x[i,4]),
                      diagnostic_mix=float(x[i,3]+x[i,4]+2*x[i,5]), horizons={})
        for j, horizon in enumerate(HORIZONS):
            if floor + horizon > total:
                continue
            moves = []
            for q, encoded in enumerate(d["query"][old[i]]):
                moves.append(dict(encounter=bv.panel[encoded][0], death_probability_delta=float(g[i,j,q,0]),
                                  terminal_HP_delta=float(g[i,j,q,1]*20)))
            result["horizons"][horizon] = dict(survival=float(x[i,j]), delta=moves,
                resources_if_alive=dict(zip(("hp","max_hp","gold","potions"),
                                            (x[i,6+4*j:10+4*j]*RESOURCE_SCALE).tolist(), strict=True)))
        rows.append(result)
    return rows


class ResearchPredictor:
    def __init__(self, device="cpu"):
        self.bv = FrozenBV(device)
        seal = read(OUT / "model-sealed.json")
        assert seal["policy"] == sha(POLICY)
        payload = torch.load(open_pin(seal["best"]), weights_only=True, map_location="cpu")
        assert payload["step"] == seal["best_step"] and payload["freeze"] == seal["freeze"]
        self.network = OV64(len(payload["weights"]["build.0.weight"])).to(device).eval()
        self.network.load_state_dict(payload["weights"], strict=True)

    def score(self, public, nodes, options, kind, behavior, floor, total):
        return evaluate(self.network, self.bv, public, nodes, options, kind, behavior, floor, total)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("public_menu", type=Path)
    cli.add_argument("--device", default="cpu")
    args = cli.parse_args()
    print(json.dumps(ResearchPredictor(args.device).score(**json.loads(args.public_menu.read_bytes())), allow_nan=False))
