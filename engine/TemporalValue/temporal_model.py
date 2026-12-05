"""T0/T1 side-route networks. The original Value class is used unchanged on bypass."""
from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F

import temp_paths  # frozen CombatValue on sys.path
from train import Value
from temporal_features import MOVE_VOCAB, ROW_TENSOR_WIDTH, SCHEMA, WINDOWS, query_layout

WIDTH, HEADS, KEY, VALUE = 40, 4, 8, 8
MECHANISM, TIME, MOVE_EMBED, BATTLE = 24, 8, 8, 40
READ = HEADS * VALUE
SCALE = KEY ** -0.5
RECEIVE = WIDTH * 2 + WINDOWS * (2 * READ + BATTLE) + READ


@dataclass(frozen=True)
class Batch:
    table: torch.Tensor
    indices: torch.Tensor
    groups: int
    rows: torch.Tensor
    weights: torch.Tensor
    windows: torch.Tensor
    moves: torch.Tensor
    alive: torch.Tensor

    def to(self, device):
        side = (self.rows, self.weights, self.windows, self.moves, self.alive)
        return Batch(self.table.to(device), self.indices.to(device), self.groups,
                     *(x.to(device) if x is not None else None for x in side))


def linear_read(k, v, q, weights):
    """Per-entity signed reads, sharing the qK product for step and cumulative."""
    dots = (q.flatten(2, 3) @ k.transpose(-1, -2)).reshape(*q.shape[:-1], k.size(-2))
    values = v.unsqueeze(2)
    step = (dots[:, :, :WINDOWS] * weights[:, None, :WINDOWS, None]) @ values
    cumulative = (dots[:, :, :WINDOWS] * weights[:, None, WINDOWS:2 * WINDOWS, None]) @ values
    long = (dots[:, :, -1] * weights[:, None, -1, None]) @ v
    b, h, t, e, d = step.shape
    step = step.permute(0, 3, 2, 1, 4).reshape(b, e, t, h*d)
    cumulative = cumulative.permute(0, 3, 2, 1, 4).reshape(b, e, t, h*d)
    return step, cumulative, long.transpose(1, 2).reshape(b, e, h*d)


class TemporalValue(nn.Module):
    queries = query_layout()

    def __init__(self, architecture, frozen_state, seed=12001):
        super().__init__()
        if architecture not in ("T0", "T1"):
            raise ValueError(architecture)
        self.architecture = architecture
        self.seed = seed
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.base = Value(WIDTH)
            self.base.load_state_dict(frozen_state, strict=True)
            self.move_embedding = nn.Embedding(MOVE_VOCAB, MOVE_EMBED, padding_idx=0)
            self.mechanism = nn.Linear(ROW_TENSOR_WIDTH + MOVE_EMBED, MECHANISM)
            self.time_embedding = nn.Embedding(WINDOWS+1, TIME)
            self.enemy_context = nn.Linear(WIDTH*2, WIDTH)
            self.key = nn.Linear(WIDTH, HEADS*KEY)
            self.value = nn.Linear(WIDTH, HEADS*VALUE)
            dims = WIDTH*2 + MECHANISM + TIME
            self.query = nn.Sequential(nn.Linear(dims, 48), nn.SiLU(), nn.Linear(48, HEADS*KEY))
            self.fuse = nn.Linear(dims + 2*READ, BATTLE)
            self.read = nn.Linear(RECEIVE, 64)
            self.delta = nn.Linear(64, 1)
            nn.init.zeros_(self.delta.weight)
            nn.init.zeros_(self.delta.bias)
            if architecture == "T1":
                self.initialize = nn.Linear(WIDTH*2, BATTLE)
                self.update = nn.Sequential(nn.Linear(2*BATTLE+WIDTH, BATTLE), nn.SiLU(), nn.Linear(BATTLE, BATTLE))
                self.recurrence_read = nn.Linear(WINDOWS*BATTLE, 64, bias=False)
                nn.init.zeros_(self.recurrence_read.weight)

    def old_components(self, batch):
        # The same operations/order as CombatValue.Value.forward up to the
        # scalar head, while retaining the independent enhanced entities.
        net = self.base
        indices = batch.indices
        r = batch.table[indices.long()]
        x = net.encode(torch.cat([net.ids(r[:, :, 1:4].long()).flatten(-2), r[:, :, 4:]], -1))
        g = r[:, :, 0].long()
        valid = (indices != 0).unsqueeze(-1)

        def pool(z):
            shape = (len(z), batch.groups, z.size(-1))
            return z.new_zeros(shape).scatter_add_(1, g.unsqueeze(-1).expand_as(z), z * valid)

        grouped = pool(x) / 5
        local = torch.cat((x, grouped.gather(1, g.unsqueeze(-1).expand_as(x))), -1)
        players = net.player(local)
        p = pool(players)[:, 0] / 5
        e = pool(net.enemy(local))[:, 1:] / 2
        occupied = pool(torch.ones_like(x[:, :, :1]))[:, 1:] > 0
        each = net.read(torch.cat((e, e.sum(1, keepdim=True).expand_as(e) / 3, p[:, None].expand_as(e)), -1))
        old = net.head(torch.cat((p, (each * occupied).sum(1)), 1)).flatten()
        return old, players, p, e

    def fixed_context(self, batch, players, p, e):
        b, enemies = batch.alive.shape
        mask = batch.alive.unsqueeze(-1)
        group = (e * mask).sum(1)
        e = (e + F.silu(self.enemy_context(torch.cat((e, group[:, None].expand_as(e) / 3), -1)))) * mask
        phase = F.silu(self.mechanism(torch.cat((batch.windows, self.move_embedding(batch.moves)), -1)))
        time = self.time_embedding.weight[None, None].expand(b, enemies, -1, -1)
        s = torch.cat((e[:, :, None].expand(-1, -1, WINDOWS+1, -1),
                       p[:, None, None].expand(-1, enemies, WINDOWS+1, -1), phase, time), -1)
        q = self.query(s).reshape(b, enemies, WINDOWS+1, HEADS, KEY).permute(0, 3, 2, 1, 4) * SCALE
        resources = players.gather(1, batch.rows.unsqueeze(-1).expand(-1, -1, WIDTH))
        k = self.key(resources).reshape(b, -1, HEADS, KEY).transpose(1, 2)
        v = self.value(resources).reshape(b, -1, HEADS, VALUE).transpose(1, 2)
        return e, group, s, k, v, q

    def recurrent(self, p, group, battlefield):
        m = self.initialize(torch.cat((p, group), -1))
        history = []
        for r in battlefield.unbind(1):
            m = m + self.update(torch.cat((m, r, p), -1))
            history.append(m)
        return torch.cat(history, -1)

    def forward(self, batch, *, bypass=False, diagnostics=False):
        if bypass:
            return self.base(batch.table, batch.indices, batch.groups)
        old, players, p, e = self.old_components(batch)
        if not e.size(1):
            return (old, None) if diagnostics else old
        e, group, s, k, v, q = self.fixed_context(batch, players, p, e)
        step, cumulative, long = linear_read(k, v, q, batch.weights)
        mask = batch.alive[:, :, None, None]
        battlefield = (F.silu(self.fuse(torch.cat((s[:, :, :WINDOWS], step, cumulative), -1))) * mask).sum(1)
        inputs = torch.cat((e, step.flatten(2), cumulative.flatten(2), long,
                            battlefield.flatten(1)[:, None].expand(-1, e.size(1), -1),
                            p[:, None].expand(-1, e.size(1), -1)), -1)
        hidden = self.read(inputs)
        history = None
        if self.architecture == "T1":
            history = self.recurrent(p, group, battlefield)
            hidden = hidden + self.recurrence_read(history)[:, None]
        delta = (self.delta(F.silu(hidden)).squeeze(-1) * batch.alive).sum(1)
        out = old + delta
        if diagnostics:
            return out, dict(q=q, step=step, cumulative=cumulative, long=long, battlefield=battlefield,
                             history=history, old=old, delta=delta)
        return out

    def engineering_state(self, base_sha):
        return dict(schema=SCHEMA, architecture=self.architecture, seed=self.seed, dtype="float32",
                    role="engineering-initial", base_sha256=base_sha, weights=self.state_dict())

    @classmethod
    def restore(cls, obj, expected_sha):
        if (obj["schema"], obj["dtype"], obj["role"], obj["base_sha256"]) != (
                SCHEMA, "float32", "engineering-initial", expected_sha):
            raise ValueError("Temporal checkpoint identity mismatch")
        weights = obj["weights"]
        if any(v.dtype != torch.float32 for v in weights.values()):
            raise ValueError("Temporal weights must be FP32")
        base = {k.removeprefix("base."): v for k, v in weights.items() if k.startswith("base.")}
        model = cls(obj["architecture"], base, obj["seed"])
        model.load_state_dict(weights, strict=True)
        return model
