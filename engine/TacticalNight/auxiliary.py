"""Cached immutable labels and a query-only forward for the independent search loss."""
import numpy as np
from supervision import objective
from policy import F, torch


class SearchLoss:
    def __init__(self, batch, search, rng, proof):
        self.bank, self.rng, self.proof = search, rng, proof
        self.grads = {}
        raw = torch.as_tensor(np.stack([r[12][1] for r in batch]), device="cuda")
        valid = raw != -999
        self.y = F.pad(raw.masked_fill(~valid, 0), (0, 7))
        self.e = F.pad(valid.byte(), (0, 7))
        self.chosen = np.array([r[4] for r in batch])
        self.menu = np.array([r[1].m for r in batch])

    def __call__(self, h, idx):
        ids = idx.numpy()
        size = self.menu[ids]
        positions = size.cumsum() - size + self.chosen[ids]
        proof = h if self.proof and not self.grads else None
        online, grad = objective(h.pred[positions], self.y[idx], self.e[idx], proof)
        bank = self.bank
        ix = np.asarray(bank.draw(self.rng, 64))
        d = bank.corpus.select(torch.from_numpy(ix))
        # All weight-independent 72-vectors are stored in physical candidate order.
        first = bank.starts[ix]
        size = bank.starts[ix+1] - first
        loc = torch.as_tensor(np.arange(size.sum()) - np.repeat(size.cumsum()-size-first, size), device="cuda")
        h.skip = h.net.direct_num(bank.direct_inputs[loc])
        net = h.net
        n = len(d["owner"])
        sparse = F.embedding_bag(d["ids"], net.emb.weight, d["offsets"], mode="sum",
                                 per_sample_weights=d["weights"], include_last_offset=True)
        ident, mech = net.static(d["identity"], d["static"])
        entity = (ident + net.cat(sparse[:n]) + net.numerical(d["num"]) + net.mechanism(mech)).tanh()
        # The existing memory.output pre-hook captures last query plus direct projection.
        net.memory(entity, sparse[n:], d["owner"], d["action_owner"], d["src"], d["tgt"],
                   torch.ones_like(d["owner"], dtype=torch.bool), d["size"])
        aux, search_grad = objective(net.tactical(h.query), bank.y[loc], bank.e[loc], proof)
        self.grads.update(grad | search_grad)
        return .10*online + .12*aux


@torch.no_grad()
def cache_inputs(h, bank):
    columns = []
    for start in range(0, len(bank.records), 128):
        bank.batch(list(range(start, min(start+128, len(bank.records)))), h)
        columns.append(h.numbers)
    bank.direct_inputs = torch.cat(columns)
    assert bank.direct_inputs.shape == (bank.starts[-1], 72)
