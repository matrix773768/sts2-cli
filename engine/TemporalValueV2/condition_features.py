"""Public condition rules for the frozen 0.113.0 A10 first-act C schema."""
from dataclasses import dataclass

import numpy as np

import revision_paths  # selects the frozen v1 feature dependencies

from temporal_features import field
from temporal_mechanics import EVENTS, species

# Effect rows begin at the trigger, then follow the affected enemy's own action
# sequence. That clock does not predict which absolute player window triggers it.
RELATIVE = ("at_trigger", "first_enemy_action", "second_enemy_action")
TRIGGERS = ("hp_loss", "unblocked_damage", "owner_death", "first_unblocked_card_attack")
COMPARISONS = ("positive", "post_damage_hp_le", "lethal")
RESETS = ("consume_stack", "every_side_start", "one_shot", "enemy_side_end_tick_wake_and_strip_plating", "player_side_end")
FLAGS = ("cap_hp_loss", "accumulate_hp_loss", "remove_power", "remove_plating", "clear_strength_family",
         "interrupt_death", "clear_removable_powers", "override_intent", "skip_attack", "after_attack",
         "capture_stacks", "damage_from_capture", "owner_exits", "spawn", "slot_split", "enemy_side_spawn_delay",
         "ring_cards_on_first_application")
VALUES = (("cap", 40), ("remaining_cap", 40), ("consume", 4), ("block", 20), ("raw_attack", 40), ("hits", 4),
          ("player_vulnerable", 100), ("player_ringing", 5), ("spawn_count", 5),
          ("spawn_hp_min", 40), ("spawn_hp_max", 40), ("attacking_children", 5),
          ("self_strength", 10), ("discard_infection", 5), ("growing_children", 5))

HEADER = ("power_observed", "present", "rule_valid", "amount", "amount_known", "eligible",
          "eligible_known", "already_triggered", "threshold", "threshold_known",
          *("type."+v for v in EVENTS), *("trigger."+v for v in TRIGGERS),
          *("comparison."+v for v in COMPARISONS), *("reset."+v for v in RESETS))
EFFECT_FIELDS = ("effect_valid", *FLAGS, *(item for key, _ in VALUES for item in (key, key+"_known")))
FIELDS = (*HEADER, *(f"{offset}.{key}" for offset in RELATIVE for key in EFFECT_FIELDS))
CONDITION_WIDTH = len(FIELDS)


@dataclass(frozen=True, slots=True)
class Effect:
    flags: tuple[str, ...] = ()
    values: tuple[tuple[str, int], ...] = ()


def effect(*flags, **values):
    return Effect(flags, tuple(values.items()))


@dataclass(frozen=True, slots=True)
class Rule:
    trigger: str
    comparison: str
    resets: tuple[str, ...]
    effects: tuple[Effect | None, Effect | None, Effect | None]
    owner: str | None = None


RULES = {
    "Slippery": Rule("hp_loss", "positive", ("consume_stack",),
                     (effect("cap_hp_loss", cap=1, consume=1), None, None)),
    "HardenedShell": Rule("hp_loss", "positive", ("every_side_start",),
                         (effect("cap_hp_loss", "accumulate_hp_loss"), None, None)),
    "Shriek": Rule("unblocked_damage", "post_damage_hp_le", ("one_shot",),
                   (effect("remove_power", "override_intent"), effect("skip_attack"),
                    effect(player_vulnerable=99)), "TerrorEel"),
    "SteamEruption": Rule("owner_death", "lethal", ("one_shot",),
                          (effect("interrupt_death", "clear_removable_powers", "override_intent"),
                           effect("skip_attack", "capture_stacks", "remove_power"),
                           effect("damage_from_capture", "owner_exits", hits=1)), "WaterfallGiant"),
    "Infested": Rule("owner_death", "lethal", ("one_shot",),
                     (effect("spawn", "enemy_side_spawn_delay", spawn_count=4, spawn_hp_min=18, spawn_hp_max=22),
                      effect("skip_attack"),
                      effect("slot_split", attacking_children=2, growing_children=2, raw_attack=7,
                             hits=1, self_strength=2, discard_infection=1)), "PhrogParasite"),
    "Plow": Rule("unblocked_damage", "post_damage_hp_le", ("one_shot",),
                 (effect("remove_power", "clear_strength_family", "override_intent"), effect("skip_attack"),
                  effect("ring_cards_on_first_application", player_ringing=1)), "CeremonialBeast"),
    "Asleep": Rule("unblocked_damage", "positive", ("one_shot", "enemy_side_end_tick_wake_and_strip_plating"),
                   (effect("remove_power", "remove_plating", "override_intent"),
                    effect("skip_attack"), effect(raw_attack=21, hits=1)), "LagavulinMatriarch"),
    "Skittish": Rule("first_unblocked_card_attack", "positive", ("player_side_end",),
                     (effect("after_attack"), None, None), "PhantasmalGardener"),
}


TYPE_START = HEADER.index("type." + EVENTS[0])
_ABSENT = np.zeros((len(EVENTS), CONDITION_WIDTH), dtype=np.float32)
_ABSENT[:, TYPE_START:TYPE_START + len(EVENTS)] = np.eye(len(EVENTS), dtype=np.float32)


def condition_key(enemy):
    powers = enemy.get("powers")
    return (species(enemy), enemy["hp"] > 0, enemy.get("max_hp") == 999_999_999,
            None if powers is None else tuple((name, amount) for name, amount in powers if name in RULES))


def encode_conditions(enemy):
    """One row per power. Public absence, unsupported presence and valid rules differ."""
    kind, alive, late_phase, known_powers = condition_key(enemy)
    if not alive:
        return np.zeros_like(_ABSENT)
    out = _ABSENT.copy()
    out[:, 0] = known_powers is not None
    for name, amount in dict(known_powers or ()).items():
        i = EVENTS.index(name)
        rule = RULES[name]
        valid = type(amount) is int and amount > 0 and rule.owner in (None, kind)
        # Once the Waterfall Giant has shed its normal health bar, its current
        # Steam is public but the one-time normal-bar trigger is already past.
        pending = valid and name == "SteamEruption" and late_phase
        eligible = None if not valid or name == "Skittish" else int(not pending)
        threshold = (amount if rule.comparison == "post_damage_hp_le" else
                     0 if rule.comparison == "lethal" else None) if valid else None
        row = [1., 1., float(valid),
               *field(amount if type(amount) is int else None, 100), *field(eligible, 1),
               float(pending), *field(threshold, 200),
               *(float(i == j) for j in range(len(EVENTS))),
               *(float(valid and rule.trigger == v) for v in TRIGGERS),
               *(float(valid and rule.comparison == v) for v in COMPARISONS),
               *(float(valid and v in rule.resets) for v in RESETS)]
        for at, after in enumerate(rule.effects):
            after = after if valid else None
            values = dict(after.values) if after else {}
            if valid and at == 0 and name == "HardenedShell":
                values["cap"] = amount  # base cap. The private in-side accumulator is excluded.
            if valid and at == 0 and name == "Skittish":
                values["block"] = amount  # the amount is public even though its latch is not.
            row.extend((float(after is not None),
                        *(float(after is not None and flag in after.flags) for flag in FLAGS),
                        *(item for key, scale in VALUES for item in field(values.get(key), scale))))
        out[i] = row
    return out
