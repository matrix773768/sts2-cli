"""Compact ragged menus, shared actor, separate run and practice critics."""
import struct
import numpy as np
import torch
from torch import nn

WIDTH = 40
class Policy(nn.Module):
    def __init__(self):
        super().__init__()
        self.table = nn.EmbeddingBag(8192, WIDTH, mode="sum")
        nn.init.normal_(self.table.weight, std=0.04)
        self.head = nn.Parameter(torch.zeros(3, WIDTH))
        self.prior = nn.Parameter(torch.tensor([0.85]))

    def export(self, path):
        np.concatenate([p.detach().numpy().flatten() for p in
                        (self.table.weight, self.head, self.prior)]).astype("<f4").tofile(path)

    def pool(self, rows):
        lengths = torch.tensor([len(x) for x in rows])
        ids = torch.from_numpy(np.concatenate(rows).astype(np.int64))
        offsets = lengths.cumsum(0) - lengths
        return self.table(ids, offsets) / lengths.sqrt()[:, None]

    def forward(self, data):
        state = self.pool([d[0] for d in data]).tanh()
        menus = [d[1] for d in data]
        n = [len(m) for m in menus]
        a = self.pool([x for m in menus for x in m])
        prior = torch.tensor([p for d in data for p in d[2]])
        scores = (a * (state + self.head[0]).repeat_interleave(torch.tensor(n), dim=0)).sum(1) + self.prior * prior
        return nn.utils.rnn.pad_sequence(scores.split(n), batch_first=True, padding_value=-torch.inf), (state * self.head[[1+d[3] for d in data]]).sum(1)

def read(path,scale=1.):
    blob = path.read_bytes()
    offset, data = 0, []
    def unpack(fmt):
        nonlocal offset
        row = struct.unpack_from(fmt, blob, offset)
        offset += struct.calcsize(fmt)
        return row
    def tokens(n):
        nonlocal offset
        a = np.frombuffer(blob, '<u2', n, offset)
        offset += n*2
        return a
    while offset < len(blob):
        steps, practice = unpack('<IB')
        start = len(data)
        for _ in range(steps):
            ns, na, idx, lp, v, r = unpack('<3H3f')
            if not practice:
                win=float(r>=1.)
                r=win+scale*(r-win)
            state = tokens(ns)
            actions, prior = [], []
            for _ in range(na):
                k, p = unpack('<Hf')
                actions.append(tokens(k))
                prior.append(p)
            assert idx < na and ns and all(len(a) for a in actions)
            data.append([state, actions, prior, practice, idx, lp, v, r, 0.])
        tail = nxt = 0.
        for row in reversed(data[start:]):
            tail = row[7] + nxt - row[6] + .97*tail
            row[8], nxt = tail, row[6]
    return data

def update(net, opt, data, scale=1.):
    actions = torch.tensor([d[4] for d in data])
    old = torch.tensor([d[5] for d in data])
    v0 = torch.tensor([d[6] for d in data])
    advantage = torch.tensor([d[8] for d in data])
    target = advantage + v0
    practice = torch.tensor([bool(d[3]) for d in data])
    for mask in (practice, ~practice):
        if mask.sum() > 1:
            a = advantage[mask]
            advantage[mask] = (a - a.mean()) / a.std().clamp_min(1e-6)
    stats = []
    parity = 0.
    with torch.no_grad():
        for ix in torch.arange(len(data)).split(384):
            logits, v = net([data[j] for j in ix])
            lp = logits.log_softmax(-1).gather(1, actions[ix,None]).flatten()
            parity = max(parity, (old[ix]-lp).abs().max().item(), (v-v0[ix]).abs().max().item())
    assert parity < 4e-5, parity
    for _ in range(2):
        for ix in torch.randperm(len(data)).split(384):
            logits,v = net([data[j] for j in ix])
            dist = torch.distributions.Categorical(logits=logits)
            logratio = dist.log_prob(actions[ix])-old[ix]
            ratio = logratio.exp()
            pg = -torch.minimum(ratio*advantage[ix], ratio.clamp(.8,1.2)*advantage[ix])
            mse = (v-target[ix]).square()
            entropy = dist.entropy()
            weight = torch.where(practice[ix], .4*scale, 1.)
            loss = (weight*(pg+.5*mse-.006*entropy)).mean()
            opt.zero_grad()
            loss.backward()
            grad = nn.utils.clip_grad_norm_(net.parameters(), .7, error_if_nonfinite=True)
            opt.step()
            stats.append([loss.item(),mse.mean().item(),entropy.mean().item(),grad.item(),(ratio-1-logratio).mean().item()])
    return dict(zip(('loss','value_mse','entropy','grad_norm','approx_kl'),np.mean(stats,axis=0).tolist()), parity=parity)
