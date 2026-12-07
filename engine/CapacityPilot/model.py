"""Widen the original Value graph and add optional local residuals."""
from collections import Counter

import torch
from torch import nn

import capacity_paths
from study_paths import OLD, PINS, pinned
from train import Value

ARMS = {"W40": (40, 154673), "W160": (160, 475073),
        "W160-DEPTH": (160, 681153), "W256": (256, 1000961)}
MODULES = ("encode", "player", "enemy", "read")
SEED = 12082026


class Residual(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.branch = nn.Sequential(nn.Linear(width, width), nn.SiLU(), nn.Linear(width, width))
        nn.init.zeros_(self.branch[-1].weight)
        nn.init.zeros_(self.branch[-1].bias)

    def forward(self, z):
        return z + self.branch(z)


def architecture(arm):
    width, count = ARMS[arm]
    model = Value(width)
    if arm == "W160-DEPTH":
        for name in MODULES:
            getattr(model, name).append(Residual(width))
    if sum(p.numel() for p in model.parameters()) != count:
        raise ValueError(f"Unexpected parameter count for {arm}")
    return model


def old_weights():
    pin = PINS["value"]
    if pin["sha256"] != OLD:
        raise ValueError("TEMP-2B continuation and FAST-1 old C pins disagree")
    path = pinned(pin)
    return torch.load(path, map_location="cpu", weights_only=True)["model"], pin


def channel_map(width):
    return torch.arange(width) % 40


def split_inputs(weight, copies, blocks, generator):
    width = len(copies)
    offsets = torch.arange(blocks)[:, None] * 40
    columns = (copies + offsets).flatten()
    multiplicity = torch.bincount(copies, minlength=40)
    # Work in FP64. Within each duplicate group the perturbations sum to zero.
    # Perturb before duplicating output rows, so every replicated output still
    # represents the same old unit at initialization.
    part = weight[:, columns] / multiplicity[copies].repeat(blocks)
    magnitude = weight.square().mean().sqrt() * .01
    for original in range(40 * blocks):
        positions = torch.where(columns == original)[0]
        if len(positions) == 1:
            continue
        noise = torch.randn((len(weight), len(positions) - 1), generator=generator,
                            dtype=weight.dtype) * magnitude
        part[:, positions[:-1]] += noise
        part[:, positions[-1]] = weight[:, original] - part[:, positions[:-1]].sum(1)
    aggregate = torch.zeros_like(weight).index_add_(1, columns, part)
    torch.testing.assert_close(aggregate, weight, atol=1e-14, rtol=1e-14)
    return part, float((aggregate - weight).abs().max())


def widened(old, width):
    if width == 40:
        return {k: v.double() for k, v in old.items()}, {}
    copies = channel_map(width)
    rng = torch.Generator().manual_seed(SEED)
    migrated = {"ids.weight": old["ids.weight"].double()}
    proof = {}
    for name in (*MODULES, "head"):
        for layer in (0, 2):
            k = f"{name}.{layer}"
            weight, bias = old[k + ".weight"].double(), old[k + ".bias"].double()
            if k != "encode.0":
                weight, proof[k] = split_inputs(weight, copies, weight.shape[1] // 40, rng)
            if k != "head.2":
                weight, bias = weight[copies], bias[copies]
            migrated[k + ".weight"], migrated[k + ".bias"] = weight, bias
    return migrated, proof


def initialize(old, arm, dtype=torch.float32):
    width, _ = ARMS[arm]
    weights, errors = widened(old, width)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(SEED)
        model = architecture(arm).to(dtype=dtype)
    state = model.state_dict()
    state.update(weights)
    model.load_state_dict(state, strict=True)
    copies = channel_map(width).tolist()
    return model, dict(copy_map=copies, multiplicities=dict(Counter(copies)),
                       fp64_input_split_max_error=errors, split_noise_seed=SEED)


def load_deploy(path, expected_sha):
    if capacity_paths.sha(path) != expected_sha:
        raise ValueError(f"Deployment digest mismatch: {path}")
    obj = torch.load(path, map_location="cpu", weights_only=True)
    ident = obj["identity"]
    if ident["role"] != "CAPACITY-0-score" or ident["old_sha256"] != OLD:
        raise ValueError("Deployment identity mismatch")
    if not all(t.dtype == torch.float32 and torch.isfinite(t).all() for t in obj["weights"].values()):
        raise ValueError("Deployment weights must be finite FP32")
    model = architecture(ident["arm"])
    model.load_state_dict(obj["weights"], strict=True)
    return model.eval(), ident
