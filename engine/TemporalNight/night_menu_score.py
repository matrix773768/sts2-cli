"""The matched B arm uses the unchanged legacy public rows without side tensors."""
from time import perf_counter_ns

import torch

from public_v2 import PublicEncoder
from value_v2 import TemporalScorer

__all__ = ["LegacyScorer", "TemporalScorer"]


class LegacyScorer:
    def __init__(self, model):
        self.model = model
        self.encoder = PublicEncoder()

    @torch.inference_mode()
    def score(self, query, stats):
        from pipeline import selected
        ends = [r["end"] for r in query["c_menu"]]
        packed = self.encoder.prepare(ends, query["deck"], stats, side=False)
        values = list(packed.hp)
        if packed.batch is not None:
            batch = packed.batch
            started = perf_counter_ns()
            losses = self.model(batch.table, batch.indices, batch.groups).tolist()
            stats["value_forward_ns"] += perf_counter_ns()-started
            for i, loss in zip(packed.positions, losses, strict=True):
                values[i] -= loss
        return selected(values, ends), values
