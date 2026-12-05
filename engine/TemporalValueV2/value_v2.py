"""TEMP-1.1 T0/T1 with a shared condition branch and per-enemy mechanism readout."""
import torch
from torch import nn
from torch.nn import functional as F

from public_v2 import ARCH_VERSION, SCHEMA, BatchV2, PublicEncoder
from condition_features import CONDITION_WIDTH, EVENTS
from temporal_model import (BATTLE, HEADS, KEY, MECHANISM, READ, RECEIVE, SCALE, TIME,
                            VALUE, WIDTH, WINDOWS, TemporalValue as TemporalV1, linear_read)
from temporal_scoring import TemporalScorer as ScorerV1

CONDITION = 24
QUERY_INPUT = WIDTH * 2 + MECHANISM + TIME + CONDITION
FUSE_INPUT = QUERY_INPUT + 2 * READ
FINAL_INPUT = RECEIVE + WINDOWS * MECHANISM + CONDITION


class TemporalValue(TemporalV1):
    schema = SCHEMA
    architecture_version = ARCH_VERSION

    def __init__(self, architecture, frozen_state, seed=12001):
        super().__init__(architecture, frozen_state, seed)
        # Both architectures receive the same newly initialized parameters.
        # TEMP-1 checkpoints are intentionally outside this initialization path.
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed + 11)
            self.condition = nn.Linear(CONDITION_WIDTH, CONDITION)
            self.query = nn.Sequential(nn.Linear(QUERY_INPUT, 48), nn.SiLU(), nn.Linear(48, HEADS * KEY))
            self.fuse = nn.Linear(FUSE_INPUT, BATTLE)
            self.read = nn.Linear(FINAL_INPUT, 64)

    def fixed_context(self, batch, players, p, e):
        n, enemies = batch.alive.shape
        alive = batch.alive.unsqueeze(-1)
        group = (e * alive).sum(1)
        e = (e + F.silu(self.enemy_context(torch.cat((e, group[:, None].expand_as(e) / 3), -1)))) * alive
        u = F.silu(self.mechanism(torch.cat((batch.windows, self.move_embedding(batch.moves)), -1)))
        u = u * alive.unsqueeze(-1)
        b = F.silu(self.condition(batch.conditions)).sum(dim=2) * alive
        time = self.time_embedding.weight[None, None].expand(n, enemies, -1, -1)
        s = torch.cat((e[:, :, None].expand(-1, -1, WINDOWS + 1, -1),
                       p[:, None, None].expand(-1, enemies, WINDOWS + 1, -1), u, time,
                       b[:, :, None].expand(-1, -1, WINDOWS + 1, -1)), -1)
        q = self.query(s) * alive.unsqueeze(-1)
        q = q.reshape(n, enemies, WINDOWS + 1, HEADS, KEY).permute(0, 3, 2, 1, 4) * SCALE
        resources = players.gather(1, batch.rows.unsqueeze(-1).expand(-1, -1, WIDTH))
        k = self.key(resources).reshape(n, -1, HEADS, KEY).transpose(1, 2)
        v = self.value(resources).reshape(n, -1, HEADS, VALUE).transpose(1, 2)
        return e, group, s, k, v, q, u, b

    def forward(self, batch, *, bypass=False, diagnostics=False):
        if bypass:
            return self.base(batch.table, batch.indices, batch.groups)
        if not isinstance(batch, BatchV2) or batch.conditions is None:
            raise ValueError("TEMP-1.1 requires version 2 condition inputs")
        if batch.conditions.shape != (*batch.alive.shape, len(EVENTS), CONDITION_WIDTH):
            raise ValueError("TEMP-1.1 condition tensor shape mismatch")
        if batch.conditions.dtype != torch.float32:
            raise ValueError("TEMP-1.1 condition tensor must be FP32")
        old, players, p, e = self.old_components(batch)
        if not e.size(1):
            return (old, None) if diagnostics else old
        e, group, s, k, v, q, u, b = self.fixed_context(batch, players, p, e)
        step, cumulative, long = linear_read(k, v, q, batch.weights)
        mask = batch.alive[:, :, None, None]
        battlefield = (F.silu(self.fuse(torch.cat((s[:, :, :WINDOWS], step, cumulative), -1))) * mask).sum(1)
        inputs = torch.cat((e, step.flatten(2), cumulative.flatten(2), long,
                            battlefield.flatten(1)[:, None].expand(-1, e.size(1), -1),
                            p[:, None].expand(-1, e.size(1), -1),
                            u[:, :, :WINDOWS].flatten(2), b), -1)
        hidden = self.read(inputs)
        history = None
        if self.architecture == "T1":
            history = self.recurrent(p, group, battlefield)
            hidden = hidden + self.recurrence_read(history)[:, None]
        delta = (self.delta(F.silu(hidden)).squeeze(-1) * batch.alive).sum(1)
        out = old + delta
        if diagnostics:
            return out, dict(q=q, step=step, cumulative=cumulative, long=long, battlefield=battlefield,
                             history=history, old=old, delta=delta, u=u, b=b, read_input=inputs)
        return out

    def engineering_state(self, base_sha):
        return dict(schema=SCHEMA, architecture_version=ARCH_VERSION, architecture=self.architecture,
                    seed=self.seed, dtype="float32", role="engineering-initial", base_sha256=base_sha,
                    weights=self.state_dict())

    @classmethod
    def restore(cls, obj, expected_sha):
        if tuple(obj.get(k) for k in ("schema", "architecture_version", "dtype", "role", "base_sha256")) != (
                SCHEMA, ARCH_VERSION, "float32", "engineering-initial", expected_sha):
            raise ValueError("TEMP-1.1 checkpoint identity mismatch")
        weights = obj["weights"]
        if any(v.dtype != torch.float32 for v in weights.values()):
            raise ValueError("Temporal weights must be FP32")
        base = {k.removeprefix("base."): v for k, v in weights.items() if k.startswith("base.")}
        model = cls(obj["architecture"], base, obj["seed"])
        model.load_state_dict(weights, strict=True)
        return model


class TemporalScorer(ScorerV1):
    def __init__(self, model):
        self.model = model.eval()
        self.encoder = PublicEncoder()
