"""Public reference action graphs for the frozen 0.113.0 A10 ruleset.

Move names are inferred from visible signatures. No game seed, native AI state,
or following row is accepted. Damage here is the move's raw per-hit amount.
"""
from dataclasses import dataclass, replace

WINDOWS = 4
ATTACK, MULTI, BUFF, DEBUFF, STATUS, DEFEND = "Attack MultiAttack Buff Debuff StatusCard Defend".split()
HEAL, SLEEP, STUN, DEATH = "Heal Sleep Stun DeathBlow".split()
TAGS = (ATTACK, MULTI, BUFF, DEBUFF, STATUS, DEFEND, HEAL, SLEEP, STUN, DEATH, "Summon", "Strategic")
POWER = ("Strength", "Dexterity", "Vigor", "Weak", "Frail", "Vulnerable", "Intangible", "Ringing",
         "SteamEruption", "Plow")
EVENTS = ("Slippery", "HardenedShell", "Shriek", "SteamEruption", "Infested", "Plow", "Asleep", "Skittish")


@dataclass(frozen=True, slots=True)
class Move:
    name: str
    tags: tuple
    after: str | None
    raw: int | None = None
    hits: int | None = None
    block: int | None = 0
    heal: int | None = 0
    self_powers: tuple = ()
    player_powers: tuple = ()
    status: tuple = ()
    effects_known: bool = True


def move(name, tags, after, raw=0, hits=0, **effects):
    return Move(name, tuple(tags.split()), after, raw, hits, **effects)


def graph(*moves):
    return {m.name: m for m in moves}


GRAPHS = {
    "Vantom": graph(
        move("INK_BLOT", ATTACK, "INKY_LANCE", 8, 1),
        move("INKY_LANCE", MULTI, "DISMEMBER", 7, 2),
        move("DISMEMBER", "Attack StatusCard", "PREPARE", 30, 1, status=(("Wound", "discard", 3),)),
        move("PREPARE", BUFF, "INK_BLOT", self_powers=(("Strength", 2),))),
    "SkulkingColony": graph(
        move("ZOOM_MOVE", ATTACK, "ZOOM_MOVE_2", 16, 1),
        move("ZOOM_MOVE_2", ATTACK, "INERTIA_MOVE", 16, 1),
        move("INERTIA_MOVE", "Attack Buff", "PIERCING_STABS_MOVE", 11, 1, self_powers=(("Strength", 4),)),
        move("PIERCING_STABS_MOVE", MULTI, "ZOOM_MOVE", 8, 2)),
    "TerrorEel": graph(
        move("CRASH_MOVE", ATTACK, "ThrashMove", 18, 1),
        move("ThrashMove", "MultiAttack Buff", "CRASH_MOVE", 4, 3, self_powers=(("Vigor", 6),)),
        move("STUN_MOVE", STUN, "TERROR_MOVE"),
        move("TERROR_MOVE", DEBUFF, "CRASH_MOVE", player_powers=(("Vulnerable", 99),))),
    "WaterfallGiant": graph(
        move("PRESSURIZE", BUFF, "STOMP", self_powers=(("SteamEruption", 20),)),
        move("STOMP", "Attack Debuff Buff", "RAM", 16, 1, self_powers=(("SteamEruption", 3),), player_powers=(("Weak", 1),)),
        move("RAM", "Attack Buff", "SIPHON", 11, 1, self_powers=(("SteamEruption", 3),)),
        move("SIPHON", "Heal Buff", "PRESSURE_GUN", heal=15, self_powers=(("SteamEruption", 3),)),
        move("PRESSURE_GUN", "Attack Buff", "PRESSURE_UP", None, 1, self_powers=(("SteamEruption", 3),)),
        move("PRESSURE_UP", "Attack Buff", "STOMP", 14, 1, self_powers=(("SteamEruption", 3),)),
        move("ABOUT_TO_BLOW", STUN, "EXPLODE", effects_known=False),
        move("EXPLODE", DEATH, None, None, 1)),
    "PhrogParasite": graph(
        move("INFECT", STATUS, "LASH", status=(("Infection", "discard", 3),)),
        move("LASH", MULTI, "INFECT", 5, 4)),
    "Wriggler": graph(
        move("SPAWNED_MOVE", STUN, None),
        move("NASTY_BITE", ATTACK, "WRIGGLE", 7, 1),
        move("WRIGGLE", "Buff StatusCard", "NASTY_BITE", self_powers=(("Strength", 2),),
             status=(("Infection", "discard", 1),))),
    "Byrdonis": graph(
        move("SWOOP", ATTACK, "PECK", 19, 1), move("PECK", MULTI, "SWOOP", 4, 3)),
    "BygoneEffigy": graph(
        move("INITIAL_SLEEP", SLEEP, "WAKE"), move("WAKE", BUFF, "SLASHES", self_powers=(("Strength", 10),)),
        move("SLEEP", SLEEP, "SLASHES"), move("SLASHES", ATTACK, "SLASHES", 15, 1)),
    "PhantasmalGardener": graph(
        move("BITE", ATTACK, "LASH", 5, 1), move("LASH", ATTACK, "FLAIL", 7, 1),
        move("FLAIL", MULTI, "ENLARGE", 1, 3), move("ENLARGE", BUFF, "BITE", self_powers=(("Strength", 3),))),
    "CeremonialBeast": graph(
        move("STAMP", BUFF, "PLOW", self_powers=(("Plow", 160),)),
        move("PLOW", "Attack Buff", "PLOW", 20, 1, self_powers=(("Strength", 2),)),
        move("STUN", STUN, "BEAST_CRY", effects_known=False),
        move("BEAST_CRY", DEBUFF, "STOMP", player_powers=(("Ringing", 1),)),
        move("STOMP", ATTACK, "CRUSH", 17, 1),
        move("CRUSH", "Attack Buff", "BEAST_CRY", 19, 1, self_powers=(("Strength", 4),))),
    "KinPriest": graph(
        move("ORB_OF_FRAILTY_MOVE", "Attack Debuff", "ORB_OF_WEAKNESS_MOVE", 9, 1, player_powers=(("Frail", 1),)),
        move("ORB_OF_WEAKNESS_MOVE", "Attack Debuff", "BEAM_MOVE", 9, 1, player_powers=(("Weak", 1),)),
        move("BEAM_MOVE", MULTI, "RITUAL_MOVE", 3, 3),
        move("RITUAL_MOVE", BUFF, "ORB_OF_FRAILTY_MOVE", self_powers=(("Strength", 3),))),
    "KinFollower": graph(
        move("QUICK_SLASH", ATTACK, "BOOMERANG", 5, 1),
        move("BOOMERANG", MULTI, "POWER_DANCE", 2, 2),
        move("POWER_DANCE", BUFF, "QUICK_SLASH", self_powers=(("Strength", 3),))),
    "LagavulinMatriarch": graph(
        move("SLEEP", SLEEP, "SLEEP"), move("WAKE_UP_MOVE", STUN, "SLASH"),
        move("SLASH", ATTACK, "DISEMBOWEL", 21, 1),
        move("DISEMBOWEL", MULTI, "SLASH2", 10, 2),
        move("SLASH2", "Attack Defend", "SOUL_SIPHON", 14, 1, block=14),
        move("SOUL_SIPHON", "Debuff Buff", "SLASH", self_powers=(("Strength", 2),),
             player_powers=(("Strength", -2), ("Dexterity", -2)))),
    "SoulFysh": graph(
        move("BECKON", STATUS, "DE_GAS", status=(("Beckon", "draw_random", 1), ("Beckon", "discard", 1))),
        move("DE_GAS", ATTACK, "GAZE", 18, 1),
        move("GAZE", "Attack StatusCard", "FADE", 8, 1, status=(("Beckon", "discard", 1),)),
        move("FADE", BUFF, "SCREAM", self_powers=(("Intangible", 2),)),
        move("SCREAM", "Attack Debuff", "BECKON", 15, 1, player_powers=(("Vulnerable", 3),))),
    "Seapunk": graph(
        move("SEA_KICK", ATTACK, "SPINNING_KICK", 13, 1),
        move("SPINNING_KICK", MULTI, "BUBBLE_BURP", 2, 4),
        move("BUBBLE_BURP", "Buff Defend", "SEA_KICK", block=8, self_powers=(("Strength", 2),))),
    "Parafright": graph(move("SLAM", ATTACK, "SLAM", None, 1)),
}

MODELS = "exact_reference static_only unknown".split()


@dataclass(frozen=True, slots=True)
class Event:
    name: str
    amount: int
    trigger: str
    alternate: str | None = None
    trigger_window: int | None = None
    spawn: tuple | None = None


@dataclass(frozen=True, slots=True)
class Window:
    step: int
    tags: tuple
    move: Move | None
    mode: str
    reason: str | None
    conditional: bool
    preview: tuple | None
    missing: tuple


@dataclass(frozen=True, slots=True)
class EnemyReference:
    slot: int
    kind: str
    alive: bool
    current: tuple
    events: tuple
    windows: tuple


def species(enemy):
    return enemy["kind"].removeprefix('MonsterId("').removesuffix('")')


def trigger_events(kind, powers):
    candidates = {
        "Slippery": ("positive_hp_loss", "per_hit_cap_1"),
        "HardenedShell": ("side_start_reset", "hp_loss_budget"),
        "Shriek": ("positive_unblocked_and_hp_le", "STUN_MOVE"),
        "SteamEruption": ("normal_bar_depleted", "ABOUT_TO_BLOW"),
        "Infested": ("owner_dies", "spawn_wrigglers"),
        "Plow": ("positive_unblocked_and_hp_le", "STUN"),
        "Asleep": ("positive_unblocked", "WAKE_UP_MOVE"),
        "Skittish": ("first_unblocked_card_attack", "grant_block_after_attack"),
    }
    return tuple(Event(name, powers[name], trigger, alternate,
                       spawn=("Wriggler", 4, 18, 22) if name == "Infested" and kind == "PhrogParasite" else None)
                 for name, (trigger, alternate) in candidates.items() if name in powers and powers[name] > 0)


def water_clock(board, powers):
    # A clean normal sequence consumes one +3 stack event per enemy action.
    # Requiring both public clocks avoids using effective attack to guess phase.
    amount = powers.get("SteamEruption", 0)
    elapsed = board["round"] - 2
    return elapsed if elapsed >= 0 and amount == 20 + 3 * elapsed else None


def phase(board, e, kind, moves, powers, current):
    signature = frozenset(current)
    matching = [m for m in moves.values() if frozenset(m.tags) == signature]
    if not matching and not e["visible_intents"] and current:
        matching = [m for m in moves.values() if m.tags and m.tags[0] == current[0]]
    clock = water_clock(board, powers) if kind == "WaterfallGiant" else None
    if clock is not None and len(matching) > 1:
        normal = ("STOMP", "RAM", "SIPHON", "PRESSURE_GUN", "PRESSURE_UP")[clock % 5]
        if moves[normal] in matching:
            return moves[normal], "static_only", "public_clock_reference"
    if kind == "CeremonialBeast" and powers.get("Plow", 0) > 0 and moves["PLOW"] in matching:
        return moves["PLOW"], "exact_reference", None
    if len(matching) == 1:
        return matching[0], "exact_reference", None
    previous = e["previous_intent"]
    if previous and len(matching) > 1:
        consistent = [m for m in matching if any(
            p.after == m.name and p.tags[0] == previous for p in moves.values())]
        # Guard the public interpretation where a damage trigger can advance an
        # enemy between intent rolls. The last kind does not disambiguate it.
        if len(consistent) == 1 and kind in ("SkulkingColony", "KinPriest", "PhantasmalGardener"):
            return consistent[0], "static_only", "previous_intent_reference"
    return None, "unknown", "ambiguous_phase" if matching else "unmapped_intent"


def enemy_reference(board, slot):
    e = board["enemies"][slot]
    kind = species(e)
    alive = e["hp"] > 0
    current = tuple(e["visible_intents"] or ([e["intent"]] if e["intent"] else []))
    powers = dict(e["powers"])
    events = trigger_events(kind, powers) if alive else ()
    if kind == "Wriggler" and not any(species(other)=="PhrogParasite" for other in board["enemies"]):
        moves = {}
    else:
        moves = GRAPHS.get(kind, {})
    conditional_kind = kind in ("TerrorEel", "WaterfallGiant", "PhrogParasite", "CeremonialBeast",
                                "LagavulinMatriarch", "BygoneEffigy")
    if alive:
        node, mode, reason = phase(board, e, kind, moves, powers, current)
    else:
        node, mode, reason = None, "unknown", "dead_slot"
    if alive and not moves:
        reason = "species_unmapped"
    steam = powers.get("SteamEruption")
    clock = water_clock(board, powers) if kind == "WaterfallGiant" else None
    gun_count = clock // 5 if clock is not None else None
    result = []
    for t in range(1, WINDOWS + 1):
        shown = node
        if node and node.name == "PRESSURE_GUN" and gun_count is not None:
            shown = replace(node, raw=23 + 5 * gun_count)
            gun_count += 1
        if node and kind == "WaterfallGiant" and node.name == "EXPLODE" and t > 1 and steam is not None:
            shown = replace(node, raw=steam)
        tags = current if t == 1 and alive else shown.tags if shown else ()
        preview = tuple(e["attack"]) if t == 1 and alive and e["attack"] is not None else None
        missing = []
        if shown is None:
            missing.extend((name, reason) for name in ("move", "raw", "hits", "effects"))
        elif shown.raw is None:
            raw_reason = {"PRESSURE_GUN": "prior_gun_uses_unknown", "EXPLODE": "captured_steam_not_in_C"}
            missing.append(("raw", raw_reason.get(shown.name, "unverified_base")))
        if shown and not shown.effects_known:
            missing.append(("effects", "special_hook"))
        if preview is None:
            missing.append(("effective_preview", "future_modifiers" if t>1 else "not_observed"))
        result.append(Window(t, tags, shown, mode, reason, conditional_kind or bool(events), preview, tuple(missing)))
        if node:
            after = node.after
            if kind == "Wriggler" and node.name == "SPAWNED_MOVE":
                roster = tuple(species(x) for x in board["enemies"])
                if roster == ("PhrogParasite",) + ("Wriggler",) * 4:
                    after = "NASTY_BITE" if slot in (1, 3) else "WRIGGLE"
            node = moves.get(after)
            if not node:
                mode, reason = "unknown", "terminal_or_unresolved_followup"
            elif conditional_kind:
                mode, reason = "static_only", "no_trigger_reference"
    return EnemyReference(slot, kind, alive, current, events, tuple(result))
