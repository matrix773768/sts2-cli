"""Weight-independent ragged columns resident on device for both PPO epochs."""
from paths import FORMS
from packed import Corpus, typed
from time import perf_counter
import torch


def transfer(tensors, device, pinned=False, meter=None):
    """Copy one contiguous buffer per dtype and expose its original column views."""
    result = dict(tensors)
    by_dtype = {}
    for key, value in tensors.items():
        if torch.is_tensor(value):
            by_dtype.setdefault(value.dtype, []).append(key)
    for keys in by_dtype.values():
        sizes = [tensors[k].numel() for k in keys]
        start = perf_counter()
        block = torch.cat([tensors[k].reshape(-1) for k in keys])
        if pinned:
            block = block.pin_memory()
        if meter is None:
            copied = block.to(device, non_blocking=pinned)
        else:
            meter.host_pack += perf_counter()-start
            meter.bytes += block.numel()*block.element_size()
            with meter.section("h2d_copy"):
                copied = block.to(device, non_blocking=pinned)
        chunks = copied.split(sizes)
        for key, chunk in zip(keys, chunks):
            result[key] = chunk.view(tensors[key].shape)
    return result


class Rollout:
    def __init__(self, records, mode, device, resident, pinned, meter=None):
        self.meter = meter
        self.cpu = Corpus(typed(records, FORMS, mode != "A2"), mode)
        self.device, self.pinned = device, pinned
        self.columns = transfer(self.cpu.data, device, pinned, meter) if resident else None

    def select(self, ids):
        if self.columns is None:
            return transfer(self.cpu.select(ids), self.device, self.pinned, self.meter)
        plan = {"states": ids}
        totals = {}
        for key, ends in self.cpu.spans.items():
            starts = ends[ids.numpy()]
            lens = ends[ids.numpy()+1] - starts
            plan[key+"_n"] = torch.from_numpy(lens)
            plan[key+"_delta"] = torch.from_numpy(lens.cumsum()-lens-starts)
            totals[key] = int(lens.sum())
        p = transfer(plan, self.device, self.pinned, self.meter)
        def expand(v, space):
            return v.repeat_interleave(p[space+"_n"], output_size=totals[space])
        def arange(size):
            return torch.arange(size, device=self.device)
        ix = {k: arange(n)-expand(p[k+"_delta"], k) for k,n in totals.items()}
        e, a, states = ix["entity"], ix["action"], p["states"]
        d = self.columns
        local = arange(len(ids))
        owner, ao = expand(local,"entity"), expand(local,"action")
        out = {k:d[k][e] for k in ("identity","num","static","degree")}
        out.update(size=len(ids),owner=owner,action_owner=ao,
                   groups=d["groups"][e]+7*(local-states)[owner],
                   group_norm=d["group_norm"].view(-1,7,1)[states].reshape(-1,1),
                   menu_norm=d["menu_norm"][states])
        for k in ("src","tgt"):
            src = d[k][a]
            out[k] = torch.where(src>=0,src+p["entity_delta"][ao],-1)
        out["link"] = d["link"][ix["link"]]+expand(p["entity_delta"],"link")[:,None]
        tokens = torch.cat((ix["etok"],ix["atok"]+self.cpu.etok_total))
        bags = torch.cat((e,a+self.cpu.entity_total))
        for k in ("ids","weights"):
            out[k] = d[k][tokens]
        lengths = d["offsets"][bags+1]-d["offsets"][bags]
        out["offsets"] = torch.nn.functional.pad(lengths.cumsum(0),(1,0))
        if "gs" in ix:
            for k in ("gs","gr"):
                edges = d[k][ix[k]]
                for col,space in enumerate(("entity","gk")):
                    edges[:,col] += expand(p[space+"_delta"],k)
                out[k] = edges
            out["gk"] = d["gk"][ix["gk"]]
            out["sender_mass"] = d["sender_mass"][ix["gk"]]
            out["receiver_norm"] = d["receiver_norm"][e]
            for k in ("free_s","free_r"):
                out[k] = d[k][ix["free"]]+expand(p["entity_delta"],"free")
        return out
