"""Independent reference, exact and unknown draw inputs for the frozen R encoder."""
from dataclasses import dataclass

import torch
from torch import nn

from draw_paths import BASE, open_pin, read
from general_model import DIRECT_DRAW, DRAW_ZONES, HEADS, META, WIDTH, R1, ResourceEncoder
from general_model import SAFE_DRAW_POWERS, SAFE_DRAW_RELICS, bucket_size, inputs
from shared_model import DEFAULT_DRAW, KNOWN_NO_DRAW, facts

# Verified per hook for the four direct non-damaging actions only.
IRRELEVANT_RELICS = {
    "AmethystAubergine", "Gorget", "JuzuBracelet", "StrikeDummy",
    "Wuppy", "NeowsTalisman", "LavaRock", "GoldenPearl", "NutritiousOyster",
}
IRRELEVANT_POWERS = {"Stampede"}
DRAW_MODIFIERS = {
    "UnceasingTop", "DarkEmbrace", "Pagestorm", "Iteration", "Hellraiser", "Speedster",
}
META_EXTRA = 4
EXACT, UNKNOWN, REFERENCE = 1, 2, 3


@dataclass
class Law:
    reference: list[float] | None
    exact: list[float | None]
    request: int | None
    status: str
    reasons: tuple[str, ...]


def marginals(board, remaining, request):
    result = []
    demand = min(request, max(0, 10-remaining))
    for zone in DRAW_ZONES:
        available = bucket_size(board, zone)
        take = min(available, demand)
        demand -= take
        if zone in ("top", "bottom"):
            result.extend([1.]*take + [0.]*(available-take))
        else:
            result.extend([take/available]*available if available else ())
    return result


def draw_probability(board, action):
    slot = action["hand_slot"]
    hand = board["hand"]
    card = hand[slot] if slot is not None else None
    kind = card["kind"] if card is not None else None
    size = sum(bucket_size(board, zone) for zone in DRAW_ZONES)
    if kind in DEFAULT_DRAW:
        request = DEFAULT_DRAW[kind][int(card["level"] > 0)]
    elif kind in KNOWN_NO_DRAW:
        request = 0
    else:
        return Law(None, [None]*size, None, "unknown_request", ())
    powers = dict(board["powers"])
    relics = {name for name,_ in board["relics"]}
    reasons = []
    if board["choice"] is not None or card["affliction"] != "None" or card["replay"] or card["enchantments"]:
        reasons.append("card_or_choice_hook")
    if kind not in DIRECT_DRAW|KNOWN_NO_DRAW:
        reasons.append("callback_may_be_interrupted")
    reasons.extend("power/"+n for n in sorted(powers.keys()-SAFE_DRAW_POWERS-IRRELEVANT_POWERS))
    reasons.extend("relic/"+n for n in sorted(relics-SAFE_DRAW_RELICS-IRRELEVANT_RELICS))
    reasons.extend("affects_draw/"+n for n in sorted(DRAW_MODIFIERS & (powers.keys()|relics)))
    # NoDraw gates the normal draw invocation. For an unaudited action this still
    # describes the reference invocation, with the full action marked unknown.
    reference = marginals(board, len(hand)-1, 0 if powers.get("NoDraw",0)>0 else request)
    if reasons:
        return Law(reference, [None]*size, request, "reference_only", tuple(reasons))
    discard = board["discard"]
    n_discard = len(discard)
    perfect_fit = (n_discard and any(reference[-n_discard:]) and
                   any(any(n=="PerfectFit" for n,_ in c["enchantments"]) for c in discard))
    if perfect_fit:
        return Law(reference, reference[:-n_discard]+[None]*n_discard, request,
                   "partial_exact", ("shuffle/PerfectFit",))
    return Law(reference, list(reference), request, "exact", ())


def fill_public(weights, metadata, board, action):
    law = draw_probability(board, action)
    h = len(board["hand"])
    exact = [0. if q is None else q for q in law.exact]
    unknown = [float(q is None) for q in law.exact]
    ref = [0.]*len(exact) if law.reference is None else law.reference
    weights[h:,:,] = torch.tensor(list(zip([0.]*len(ref), exact, unknown, ref)), dtype=weights.dtype).reshape(-1,4)
    metadata[6] = sum(exact)/8
    metadata[7] = sum(unknown)/35
    metadata[8] = int(law.status == "exact")
    metadata[META:] = metadata.new_tensor([sum(ref)/8, law.reference is not None,
                                           bool(law.reasons), law.status == "partial_exact"])
    return dict(request=law.request, status=law.status, reasons=law.reasons,
                base_positive=any(ref), exact_positive=any(exact), base_mass=sum(ref), exact_mass=sum(exact))


def expanded(value, context, actions):
    old_w=value["weights"]
    old_m=value["meta"]
    w=old_w.new_zeros((*old_w.shape[:-1],4))
    w[...,:3]=old_w
    m=old_m.new_zeros((len(old_m),META+META_EXTRA))
    m[...,:META]=old_m
    by_id={a["native"]:a for a in context["actions"]}
    laws=[fill_public(w[i],m[i],context["board"],by_id[a]) for i,a in enumerate(actions)]
    return dict(value, weights=w, meta=m, laws=laws)


class ProbabilityEncoder(ResourceEncoder):
    def material(self, context, deck, actions):
        return expanded(super().material(context,deck,actions), context, actions)


class R1P(R1):
    def __init__(self):
        super().__init__()
        old_width = 48 + 3*HEADS*WIDTH + META
        self.fuse[0] = nn.Linear(old_width + HEADS*WIDTH + META_EXTRA,32)

    def forward(self, common, entity, match, weights, meta):
        hidden=self.base[:3](common)
        base=self.base[3](hidden).flatten()
        readout=self.reads(common,entity,match,weights)
        split=3*HEADS*WIDTH
        x=torch.cat((hidden,readout[:,:split],meta[:,:META],readout[:,split:],meta[:,META:]),-1)
        return base+self.fuse(x).flatten()


def initial():
    ref=read(BASE/"fit-primary.json")["points"]["0"]["R1"]["weight"]
    old=torch.load(open_pin(ref),map_location="cpu",weights_only=False)
    model=R1P()
    params=old["model"]
    with torch.no_grad():
        for name,value in model.named_parameters():
            if name=="fuse.0.weight":
                value[:, :params[name].shape[1]].copy_(params[name])
            else:
                value.copy_(params[name])
    return model,ref
