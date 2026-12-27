"""Reference C scoring, cache the frozen encoder and build additive public features."""

from env1 import *
import numpy as np
import torch
from train import Value
from encode import token
import time


def load_teacher():
    spec = read(REPO / "configs/rep-battle-official.json")["jb"]
    f = ASSET / spec["path"]
    assert (
        pin(f)
        == spec["sha256"]
        == "04d529d7d4b78f021fae1d56ef5afc089a36ea9701e454edd0ebd4cab49c4d02"
    )
    net = Value().eval()
    # The pinned local checkpoint also carries a numpy RNG state.
    net.load_state_dict(torch.load(f, weights_only=False, map_location="cpu")["model"])
    return net


def latent(net, t):
    u = torch.cat([net.ids(t[:, 1:4].long()).flatten(1), t[:, 4:]], 1)
    x = net.encode(u)
    a = net.player[0]
    h = torch.nn.functional.silu(torch.nn.functional.linear(x, a.weight[:, :40], a.bias))
    # Player local term, rank-one contribution, separate enemy and context groups.
    cross = (h[:, :8, None] * x[:, None, 8:12]).flatten(1)
    val = torch.cat([x, h[:, :24], cross], 1)
    groups = t[:, 0].long()
    groups[t[:, 1] == token("deck")] = 6
    groups[0] = 7
    val[0] = 0
    return val, groups


def assemble(val, grp, idx, rules):
    # Independent full-state reduction, no dependence on the ordering of queries.
    g = grp[idx]
    n = len(idx)
    x = val[idx]
    buckets = x.new_zeros(n, 8, 96)
    buckets.scatter_add_(1, g[:, :, None].expand_as(x), x)
    alive = (g[:, :, None] == torch.arange(1, 6, device=x.device)).any(1)
    return torch.cat(
        [buckets[:, 6, :40], buckets[:, 0], buckets[:, 1:6, :40].flatten(1), alive, rules], 1
    )


@torch.no_grad()
def run(loc):
    guard()
    records = read(loc / "menus.json")["menus"]
    data = np.load(loc / "menus.npz")
    net = load_teacher()
    t = torch.from_numpy(data["bank"])
    val, grp = latent(net, t)
    ref, features = [], []
    started = time.perf_counter()
    for idx, rules in zip(
        torch.from_numpy(data["idx"]).split(512), torch.from_numpy(data["rules"]).split(512)
    ):
        ref.append(net(t, idx, 6))
        features.append(assemble(val, grp, idx, rules))
    elapsed = time.perf_counter() - started
    ref = torch.cat(ref).numpy()
    X = torch.cat(features).numpy()
    hp = (data["rules"][:, 0] * 80).round()
    errors = []
    for m in records:
        sl = slice(m["start"], m["start"] + m["n"])
        if m["historic"] is not None:
            errors.extend(abs(hp[sl] - ref[sl] - m["historic"]))
        assert np.all(X[sl, :40] == X[m["start"], :40])
    print("Teacher", len(ref), len(errors), np.percentile(errors, [50, 95, 100]), elapsed)
    assert np.isfinite(X).all() and np.isfinite(ref).all() and max(errors) < 0.001
    # Native cold-start encoder has the same frozen input weights, output-major transposed.
    with (loc / "stem.bin").open("xb") as f:
        net.ids.weight.numpy().tofile(f)
        for a in (net.encode[0], net.encode[2], net.player[0]):
            a.weight[:, : 40 if a is net.player[0] else a.in_features].T.numpy().copy().tofile(f)
            a.bias.numpy().tofile(f)
    with (loc / "features.npz").open("xb") as f:
        np.savez(f, X=X, y=ref, rows=val.numpy(), groups=grp.numpy(), hp=hp)
    write(
        loc / "teacher.json",
        dict(
            old=len(errors),
            max_error=max(errors),
            states=len(X),
            stem=pin(loc / "stem.bin"),
            elapsed=elapsed,
            features=pin(loc / "features.npz"),
        ),
    )


if __name__ == "__main__":
    run(OUT / sys.argv[1])
