"""Versioned temporal features built from the same boundary data offline and online."""
from dataclasses import dataclass
from zlib import crc32

import numpy as np

from temporal_mechanics import EVENTS, MODELS, POWER, TAGS, WINDOWS, enemy_reference

SCHEMA = "sts2.rep12.temporal-c.v1"
FPS = "0.113.0/A10/act1/solo/no-dread"
POOLS = ("top", "bag", "bottom", "discard")
LEGACY_ZONES = ("hand", "play", "discard", "exhaust", "top", "bottom", "bag")
DRAW_REASONS = ("outside_C", "pending_choice", "draw_veto", "unclassified_player_power",
                "unclassified_relic", "opening_card_hook", "shuffle_order_hook",
                "later_shuffle_members", "static_reference")
# Only effects checked as neutral for the normal opening draw quantity/piles.
NEUTRAL_RELICS = frozenset("""
BurningBlood GoldenPearl WingedBoots StoneHumidifier FishingRod ArcaneScroll
Kaleidoscope BoomingConch LeadPaperweight NeowsTorment Anchor Vajra
OddlySmoothStone BloodVial OldCoin Strawberry Pear Mango BagOfPreparation
PotionBelt Lantern RedSkull VenerableTeaSet PotionPouch LostCoffer
""".split())
NEUTRAL_POWERS = frozenset("""
Strength Dexterity Weak Frail Vulnerable Thorns Plating Metallicize
Barricade Corruption Juggernaut Enrage Rage Ritual Vigor Intangible
DemonForm FeelNoPain FlameBarrier NoBlock DoubleTap Artifact
""".split())
# A conservative trigger whitelist is independent of card play legality.
OPENING_CARDS = {"HowlFromBeyond", "Bombardment", "Hellraiser", "Tyranny"}
VETO_POWERS = {"NoDraw", "Scrutiny"}
CHOICE_POWERS = {"Stratagem"}
SHUFFLE_ENCHANTMENTS = {"PerfectFit"}
STATUS_TYPES = ("Wound", "Infection", "Beckon", "Dazed", "Slimed", "Burn")
ROW_TENSOR_WIDTH = (
    len(TAGS) + 2 + len(MODELS) + 1 + 6 * 2 + 1 + 2 * len(POWER)
    + 2 * len(EVENTS) + 3 + len(STATUS_TYPES) + (1 + len(POOLS)) * len(MODELS) + len(DRAW_REASONS) + 3
)
MOVE_VOCAB = 257


@dataclass(frozen=True, slots=True)
class QueryWindow:
    kind: str
    first: int | None
    last: int | None


def query_layout(mechanism_windows=()):
    """The v1 slot contract deliberately reserves mechanism-window queries."""
    if mechanism_windows:
        raise ValueError("Mechanism-window queries are disabled in v1")
    return (*[QueryWindow("fixed", t, t) for t in range(1, WINDOWS+1)], QueryWindow("global", None, None))


@dataclass(frozen=True, slots=True)
class Draw:
    # A cell's mode describes its reference calculation. F=None is unknown.
    pools: dict
    opening: int
    quotas: tuple
    mode: tuple
    reasons: tuple


@dataclass(frozen=True, slots=True)
class PublicFeatures:
    draw: Draw
    enemies: tuple


def cards_in(board, zones):
    for zone in zones:
        if zone == "bag":
            yield from (c for c, n in board[zone])
        else:
            yield from board[zone]


def draw_reference(board):
    opening = len(board["hand"])
    quotas = (min(5, max(0, 10 - opening)), 5, 5, 5)
    sizes = {z: len(board[z]) if z != "bag" else sum(n for _, n in board[z]) for z in POOLS}
    phase = board.get("phase")
    powers = {name for name, _ in board["powers"]}
    relics = {name for name, _ in board["relics"]}
    reasons = []
    blocked = []
    if phase != "PlayerTurnStart":
        blocked.append("outside_C")
    if board["choice"] is not None:
        blocked.append("pending_choice")
    if powers & VETO_POWERS:
        blocked.append("draw_veto")
    if powers - NEUTRAL_POWERS:
        reasons.append("unclassified_player_power")
    if relics - NEUTRAL_RELICS:
        reasons.append("unclassified_relic")
    cards = list(cards_in(board, LEGACY_ZONES))
    if any(c["kind"] in OPENING_CARDS for c in cards):
        reasons.append("opening_card_hook")
    shuffle_hook = any(any(k in SHUFFLE_ENCHANTMENTS for k, _ in c["enchantments"]) for c in cards)
    shuffle_hook |= bool(powers & CHOICE_POWERS)
    if shuffle_hook:
        reasons.append("shuffle_order_hook")

    pools = {z: [] for z in POOLS}
    modes = []
    why = []
    before = 0
    total = 0
    draw_count = sum(sizes[z] for z in POOLS[:-1])
    # Future unknown discard membership is separate from a known prefix of
    # today's draw pile. Preserve the prefix rather than masking the whole C.
    for t, quota in enumerate(quotas, 1):
        total += quota
        offset = 0
        statuses = []
        reasons_t = list(blocked) + reasons
        for z in POOLS:
            size = sizes[z]
            consumed = min(size, max(0, total - offset))
            boundary_shuffle = z == "discard" and total > draw_count
            unknown = bool(blocked or (boundary_shuffle and shuffle_hook))
            if z == "discard" and t > 1 and total > draw_count and before < draw_count + size:
                if "later_shuffle_members" not in reasons_t:
                    reasons_t.append("later_shuffle_members")
            if unknown:
                state = "unknown"
            elif any(r != "shuffle_order_hook" for r in reasons):
                state = "static_only"
            elif boundary_shuffle and t > 1 and quotas[0] <= draw_count:
                # After a clean t=1 shuffle has already occurred, the remainder
                # of its permutation can still be read through later openings.
                state = "static_only"
            else:
                state = "exact_reference"
            if z == "discard" and size and state == "static_only" and not reasons_t:
                reasons_t.append("static_reference")
            cards_f = (None,) * size if unknown else (
                (consumed / size,) * size if z in ("bag", "discard") and size else
                tuple(float(i < consumed) for i in range(size))
            )
            pools[z].append((cards_f, state))
            if size:
                statuses.append(MODELS.index(state))
            offset += size
        modes.append(MODELS[max(statuses, default=2 if blocked else 0)])
        why.append(tuple(reasons_t))
        before = total
    return Draw(pools, opening, quotas, tuple(modes), tuple(why))


def encode_public(board, *, rules=FPS):
    if rules != FPS:
        raise ValueError("Unsupported public ruleset")
    if board.get("terminal") is not None:
        raise ValueError("Terminal outcomes bypass the value network")
    return PublicFeatures(draw_reference(board), tuple(enemy_reference(board, i) for i in range(len(board["enemies"]))))


def resource_rows(board, deck_size, draw):
    """Gather only native combat instances, keeping legacy entity positions."""
    rows = []
    weights = []
    pos = 1 + deck_size  # player row and permanent deck remain in legacy p
    for z in LEGACY_ZONES:
        size = sum(n for _, n in board[z]) if z == "bag" else len(board[z])
        if z not in POOLS and z != "hand":
            pos += size
            continue
        for j in range(size):
            f = [draw.pools[z][t][0][j] for t in range(WINDOWS)] if z in POOLS else [1.] * WINDOWS
            before = 1. if z == "hand" else 0.
            step = []
            for v in f:
                step.append(v - before if v is not None and before is not None else 0.)
                before = v
            rows.append(pos + j)
            # Cumulative includes retained at t=0, counted once, and M_global
            # sees each live resource exactly once. Mask channels travel via draw.
            weights.append([*step, *(0. if v is None else v for v in f), 1.])
        pos += size
    return rows, weights


def onehot(values, vocab):
    return [float(x in values) for x in vocab]


def field(n, scale):
    return [0. if n is None else n / scale, float(n is not None)]


def token(name):
    return 0 if name is None else 1 + crc32(name.encode("utf-8")) % (MOVE_VOCAB - 1)


def pack_windows(reference, draw):
    rows = []
    move_ids = []
    event_by_kind = {event.name: event for event in reference.events}
    event_data = [v for name in EVENTS for v in field(event_by_kind[name].amount if name in event_by_kind else None, 40)]
    for window in reference.windows:
        m = window.move
        supported = m is not None and m.effects_known
        t = window.step - 1
        attack = window.preview or (None, None)
        self_powers = dict(m.self_powers) if supported else {}
        player_powers = dict(m.player_powers) if supported else {}
        tags_known = bool(window.tags)
        rows.append([
            *onehot(window.tags, TAGS), float(tags_known), float(reference.alive),
            *onehot((window.mode,), MODELS), float(window.conditional),
            *field(m.raw if m else None, 40), *field(m.hits if m else None, 4),
            *field(attack[0], 40), *field(attack[1], 4),
            *field(m.block if supported else None, 20), *field(m.heal if supported else None, 20),
            float(supported), *(self_powers.get(p, 0) / 10 for p in POWER),
            *(player_powers.get(p, 0) / 10 for p in POWER),
            *event_data, (sum(n for _, _, n in m.status) / 5 if supported else 0.),
            float(any(z == "discard" for _, z, _ in m.status) if supported else False),
            float(any(z == "draw_random" for _, z, _ in m.status) if supported else False),
            *(sum(n for k, _, n in m.status if k==kind) / 5 if supported else 0. for kind in STATUS_TYPES),
            *onehot((draw.mode[t],), MODELS),
            *(v for z in POOLS for v in onehot((draw.pools[z][t][1],), MODELS)),
            *onehot(draw.reasons[t], DRAW_REASONS), draw.opening / 10, draw.quotas[t] / 10, reference.slot / 8,
        ])
        move_ids.append(token(reference.kind + "/" + m.name if m else None))
    # The global query reads current public facts but has its own timestep.
    result = np.asarray([*rows, rows[0]], dtype=np.float32)
    assert result.shape == (WINDOWS + 1, ROW_TENSOR_WIDTH)
    return result, [*move_ids, move_ids[0]]
