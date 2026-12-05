"""Isolated candidate scorer and common offline/online tensor materializer."""
from dataclasses import dataclass
from time import perf_counter_ns as ns

import numpy as np
import orjson
import torch

from temporal_features import ROW_TENSOR_WIDTH, SCHEMA, WINDOWS, encode_public, pack_windows, query_layout, resource_rows
from temporal_model import Batch, TemporalValue

BOARD_FIELDS = frozenset("round turn stars phase hp max_hp energy max_energy block gold hand discard exhaust play top bag bottom enemies powers relics potions potion_slots choice terminal".split())
ENEMY_FIELDS = frozenset("kind hp max_hp block intent visible_intents previous_intent consecutive attack powers".split())


def public_payload(board):
    if board.keys() - BOARD_FIELDS:
        board = {k: v for k, v in board.items() if k in BOARD_FIELDS}
    if any(e.keys() - ENEMY_FIELDS for e in board["enemies"]):
        board = {**board, "enemies": [{k:v for k,v in e.items() if k in ENEMY_FIELDS} for e in board["enemies"]]}
    return board


@dataclass(frozen=True)
class Prepared:
    batch: Batch
    positions: tuple
    hp: tuple
    features: tuple


class PublicEncoder:
    schema = SCHEMA
    queries = query_layout()

    def __init__(self):
        self.rows = None

    def prepare(self, boards, deck, stats=None, *, side=True):
        return self.prepare_pairs(boards, (deck,)*len(boards), stats, side=side)

    @torch.inference_mode(False)
    def prepare_pairs(self, boards, decks, stats=None, *, side=True):
        """Also accepts distinct decks for a multi-source training batch."""
        from pipeline import MenuRows

        if len(boards) != len(decks):
            raise ValueError("Each public C requires its permanent deck")
        positions = tuple(i for i, b in enumerate(boards) if b.get("terminal") is not True)
        hp = tuple(float(b["hp"]) for b in boards)
        if not positions:
            return Prepared(None, positions, hp, ())
        start = ns()
        if self.rows is None or len(self.rows.table) > 50000:
            self.rows = MenuRows()
        board_rows = self.rows
        live = [public_payload(boards[i]) for i in positions]
        live_decks = [decks[i] for i in positions]
        try:
            cache = {}
            deck_keys = {}
            indices = []
            for board, deck in zip(live, live_decks, strict=True):
                ident = id(deck)
                if ident not in deck_keys:
                    deck_keys[ident] = orjson.dumps(deck)
                key = deck_keys[ident]
                if key not in cache:
                    cache[key] = [board_rows.card(c) for c in deck]
                indices.append(board_rows.encode(board, cache[key], key))
        finally:
            board_rows.menu_ids.clear()
        groups = 1 + max(len(b["enemies"]) for b in live)
        idx = np.zeros((len(live), max(map(len, indices))), dtype=np.int32)
        for i, row in enumerate(indices):
            idx[i, :len(row)] = row
        table = board_rows.materialize()
        local_ns = ns() - start
        if not side:
            if stats is not None:
                stats["legacy_encode_ns"] += local_ns
                stats["rows"] += len(live)
                stats["menus"] += 1
            return Prepared(Batch(table, torch.from_numpy(idx), groups, None, None, None, None, None),
                            positions, hp, ())
        start = ns()

        features = tuple(encode_public(b) for b in live)
        resources = [resource_rows(b, len(deck), f.draw) for b, deck, f in zip(live, live_decks, features, strict=True)]
        feature_ns = ns() - start
        start = ns()

        max_resources = max(1, max(len(xs) for xs, _ in resources))
        n = len(live)
        card_rows = np.zeros((n, max_resources), dtype=np.int64)
        weights = np.zeros((n, 2*WINDOWS+1, max_resources), dtype=np.float32)
        windows = np.zeros((n, groups-1, WINDOWS+1, ROW_TENSOR_WIDTH), dtype=np.float32)
        moves = np.zeros((n, groups-1, WINDOWS+1), dtype=np.int64)
        alive = np.zeros((n, groups-1), dtype=np.bool_)
        for i, ((xs, w), facts) in enumerate(zip(resources, features, strict=True)):
            if xs:
                assert max(xs) < len(indices[i])
                card_rows[i, :len(xs)] = xs
                weights[i, :, :len(xs)] = np.asarray(w, dtype=np.float32).T
            for e in facts.enemies:
                windows[i, e.slot], moves[i, e.slot] = pack_windows(e, facts.draw)
                alive[i, e.slot] = e.alive
        tensors = (idx, card_rows, weights, windows, moves, alive)
        legacy, *side = map(torch.from_numpy, tensors)
        b = Batch(table, legacy, groups, *side)
        if stats is not None:
            stats["legacy_encode_ns"] += local_ns
            stats["public_reconstruct_ns"] += feature_ns
            stats["temporal_pack_ns"] += ns() - start
            stats["rows"] += n
            stats["menus"] += 1
        return Prepared(b, positions, hp, features)


class TemporalScorer:
    def __init__(self, model):
        self.model = model.eval()
        self.encoder = PublicEncoder()

    @torch.inference_mode()
    def score(self, query, stats=None, *, bypass=False):
        from pipeline import selected

        ends = [x["end"] for x in query["c_menu"]]
        q = self.encoder.prepare(ends, query["deck"], stats, side=not bypass)
        values = list(q.hp)
        if q.batch is not None:
            start = ns()
            l = self.model(q.batch, bypass=bypass).tolist()
            if stats is not None:
                stats["value_forward_ns"] += ns() - start
            for i, loss in zip(q.positions, l, strict=True):
                values[i] -= loss
        return selected(values, ends), values


def initialized(architecture, baseline, *, nonzero_probe=False):
    model = TemporalValue(architecture, baseline.state_dict()).cpu().eval()
    if nonzero_probe:
        # A reproducible untrained path-variation probe for timing only.
        # It is unrelated to the training smoke weights or model selection.
        with torch.no_grad():
            model.delta.weight.copy_(torch.linspace(-0.10, 0.10, 64).reshape(1, 64))
            if architecture == "T1":
                generator = torch.Generator().manual_seed(12002)
                model.recurrence_read.weight.copy_(torch.randn((64, WINDOWS*40), generator=generator) * 0.015)
    return model
