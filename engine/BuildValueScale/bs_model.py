"""Compatible BV64 with an optional head on the unchanged fused construction readout."""
import torch
from torch import nn
from torch.nn import functional as F

from model_bv import BV64, D, objective as original_loss


class ProgressBV64(BV64):
    def __init__(self):
        super().__init__()
        self.progress = nn.Linear(48, 1)

    def score_queries(self, encoded, resources, query):
        # The two inherited heads and query path follow OUTER-1 exactly.
        z, mask, summary = encoded
        qtag, tag, num, roster, context = query
        active = tag[..., 0] != 0
        enemy = self.enemy(torch.cat((self.ids(tag).sum(-2)*.4, num), -1))
        mass = num[..., 4:5]*active.unsqueeze(-1)
        esum = (enemy*mass).sum(-2)
        eavg = esum/mass.sum(-2).clamp_min(1.e-6)
        emax = enemy.masked_fill(~active.unsqueeze(-1), -torch.inf).amax(-2)
        emax = torch.where(torch.isfinite(emax), emax, 0.)
        q = self.encounter(torch.cat((self.ids(qtag), esum, eavg, emax, roster, context), -1))
        k, v = self.reader_key(z), self.reader_value(z)
        logits = (q @ k.transpose(1,2))*D**-.5
        weights = logits.masked_fill(~mask[:,None,:], -torch.inf).softmax(-1)
        attention = weights @ v
        gate = torch.sigmoid(logits)*mask[:,None,:]
        pooled = (gate @ v)/8
        repeats = q.shape[1]
        h = self.fuse(torch.cat((q, attention, pooled, summary[:,None,:].expand(-1,repeats,-1),
                                 resources[:,None,:].expand(-1,repeats,-1)), -1))
        return torch.cat((self.death(h), self.loss(h), self.progress(h)), -1)


def model(name, state, device):
    if name == "BV64-PROGRESS":
        out = ProgressBV64()
        missing, unexpected = out.load_state_dict(state, strict=False)
        assert set(missing) in (set(), {"progress.weight", "progress.bias"}) and not unexpected
    else:
        assert name in ("BV64-DATA", "BV64-OUTER1")
        out = BV64()
        out.load_state_dict(state, strict=True)
    return out.to(device)


def losses(pred, targets):
    dead,h,y,z,known = targets
    loss, death_loss, survive_loss = original_loss(pred, dead,h,y)
    if pred.shape[-1] == 3:
        progress_loss = ((pred[:,2].sigmoid()-z).square()*known).sum()/known.sum().clamp_min(1.)
    else:
        progress_loss = loss.detach()*0.
    return loss+progress_loss, death_loss, survive_loss, progress_loss
