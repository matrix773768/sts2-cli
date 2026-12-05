"""TEMP-1.1 schema and materializer. The original TEMP-1 objects stay readable."""
from dataclasses import dataclass, fields, replace
from time import perf_counter_ns

import numpy as np
import torch

from condition_features import CONDITION_WIDTH, EVENTS, condition_key, encode_conditions
from temporal_features import FPS, PublicFeatures as PublicFeaturesV1, encode_public as encode_v1
from temporal_model import Batch
from temporal_scoring import PublicEncoder as EncoderV1, public_payload

SCHEMA = "sts2.rep12.temporal-c.v2"
ARCH_VERSION = "sts2.rep12.temporal-value.v2"


@dataclass(frozen=True)
class BatchV2(Batch):
    conditions: torch.Tensor | None = None

    def to(self, device):
        return replace(self, **{
            f.name: value.to(device)
            for f in fields(self)
            if isinstance(value := getattr(self, f.name), torch.Tensor)
        })


@dataclass(frozen=True, eq=False)
class PublicFeaturesV2:
    base: PublicFeaturesV1
    conditions: np.ndarray


def encode_public(board, *, rules=FPS):
    board = public_payload(board)
    return PublicFeaturesV2(encode_v1(board, rules=rules), pack_conditions(board))


def pack_conditions(board, cache=None):
    cache = {} if cache is None else cache
    rows = []
    for enemy in board["enemies"]:
        key = condition_key(enemy)
        if key not in cache:
            cache[key] = encode_conditions(enemy)
        rows.append(cache[key])
    return np.stack(rows) if rows else np.zeros((0, len(EVENTS), CONDITION_WIDTH), np.float32)


class PublicEncoder(EncoderV1):
    schema = SCHEMA

    @torch.inference_mode(False)
    def prepare_pairs(self, boards, decks, stats=None, *, side=True):
        prep = super().prepare_pairs(boards, decks, stats, side=side)
        if prep.batch is None:
            return prep
        b = prep.batch
        cond = None
        records = ()
        if side:
            start = perf_counter_ns()
            rows = np.zeros((len(prep.positions), b.groups - 1, len(EVENTS), CONDITION_WIDTH), np.float32)
            cache = {}
            packed = tuple(pack_conditions(public_payload(boards[i]), cache) for i in prep.positions)
            for j, cell in enumerate(packed):
                rows[j, :len(cell)] = cell
            cond = torch.from_numpy(rows)
            records = tuple(PublicFeaturesV2(a, r) for a, r in zip(prep.features, packed, strict=True))
            if stats is not None:
                stats["condition_pack_ns"] += perf_counter_ns() - start
        return replace(prep, batch=BatchV2(b.table, b.indices, b.groups, b.rows, b.weights, b.windows,
                                           b.moves, b.alive, cond), features=records)
