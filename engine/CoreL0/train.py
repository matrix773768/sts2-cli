"""Single-threaded PPO. Ragged entity tensors and strictly local menu indices."""
import struct
import numpy as np
import torch
from torch import nn

class Network(nn.Module):
    def __init__(self):
        super().__init__()
        self.ids = nn.Embedding(2048, 24)
        self.entity = nn.Linear(55, 24)
        self.state = nn.Linear(48, 24)
        self.action = nn.Linear(96, 24)
        self.logit = nn.Linear(24, 1)
        self.value = nn.Linear(24, 1)

    def forward(self, items):
        rows = torch.from_numpy(np.concatenate([i[0] for i in items]))
        enc = self.entity(torch.cat([self.ids(rows[:, 0].long()), rows[:, 1:]], 1)).relu()
        starts = np.cumsum([0] + [len(i[0]) for i in items[:-1]])
        spans = torch.tensor([i[1] for i in items])
        state_rows = np.concatenate([np.arange(s, s+n) for s, n in zip(starts, spans.tolist())])
        owner = torch.arange(len(items)).repeat_interleave(spans)
        pooled = enc.new_zeros(len(items), 24).index_add_(0, owner, enc[state_rows]) / spans[:, None]
        state = self.state(torch.cat([enc[starts], pooled], 1)).relu()
        counts = [len(i[2]) for i in items]
        links = np.concatenate([i[2].astype(np.int64)+s for i, s in zip(items, starts)])
        actions = torch.cat([state.repeat_interleave(torch.tensor(counts), dim=0), enc[links].flatten(1)], 1)
        flat = self.logit(self.action(actions).relu()).flatten()
        logits = nn.utils.rnn.pad_sequence(flat.split(counts), batch_first=True, padding_value=-torch.inf)
        return logits, self.value(state).flatten()

    def export(self, path):
        with path.open("wb") as f:
            for p in self.parameters():
                f.write(p.detach().numpy().astype("<f4").tobytes())

def gae(values, reward):
    adv = np.empty(len(values), dtype=np.float32)
    tail, nxt = 0., reward
    for j in reversed(range(len(values))):
        tail = nxt - values[j] + .95 * tail
        adv[j], nxt = tail, values[j]
    return adv

def read_batch(path):
    blob = path.read_bytes()
    offset, data, episodes = 0, [], []
    while offset < len(blob):
        n, reward = struct.unpack_from("<If", blob, offset)
        offset += 8
        start = len(data)
        for _ in range(n):
            m, state, k, action, lp, v = struct.unpack_from("<4I2f", blob, offset)
            offset += 24
            rows = np.frombuffer(blob, "<f4", 32*m, offset).reshape(m, 32)
            offset += rows.nbytes
            links = np.frombuffer(blob, "<u4", 3*k, offset).reshape(k, 3)
            offset += links.nbytes
            assert 0 <= action < k and links.max() < m
            data.append((rows, state, links, action, lp, v))
        episodes.append(gae([x[5] for x in data[start:]], reward))
    return data, torch.from_numpy(np.concatenate(episodes))

def optimize(net, opt, path):
    data, adv = read_batch(path)
    actions = torch.tensor([i[3] for i in data])
    old = torch.tensor([i[4] for i in data])
    values = torch.tensor([i[5] for i in data])
    target = adv + values
    metrics = []
    advantages = (adv-adv.mean()) / (adv.std()+1e-8)
    # All producer decisions must match this frozen deployment before optimization.
    with torch.no_grad():
        err = 0.
        for ix in torch.arange(len(data)).split(256):
            logits, v = net([data[j] for j in ix])
            lp = logits.log_softmax(-1).gather(1, actions[ix,None]).flatten()
            err = max(err, (lp-old[ix]).abs().max().item(), (v-values[ix]).abs().max().item())
        assert err < 3e-5, err
    for _ in range(3):
        for ix in torch.randperm(len(data)).split(256):
            logits, v = net([data[j] for j in ix])
            dist = torch.distributions.Categorical(logits=logits)
            ratio = (dist.log_prob(actions[ix])-old[ix]).exp()
            pg = -torch.minimum(ratio*advantages[ix], ratio.clamp(.8,1.2)*advantages[ix]).mean()
            vl = (v-target[ix]).square().mean()
            ent = dist.entropy().mean()
            loss = pg+.5*vl-.01*ent
            opt.zero_grad()
            loss.backward()
            grad = nn.utils.clip_grad_norm_(net.parameters(), .5, error_if_nonfinite=True)
            opt.step()
            metrics.append([loss.item(), vl.item(), ent.item(), grad.item(), (ratio-1).abs().mean().item()])
    return dict(zip(["loss","value_mse","entropy","grad","mean_abs_ratio_delta"],np.mean(metrics,axis=0).tolist()), parity=err, advantage=adv.mean().item(), advantage_sd=adv.std().item())
