"""Semantic translation at a matched decision. Unlinked actions fail closed."""
from collections import Counter
import re

from ceiling01_capture import normalized_id as name
from ceiling02_paths import CEILING1, CEILING2, HARD_AUDIT


class Difference(Exception):
    def __init__(self, category, **evidence):
        self.category = category
        self.evidence = evidence
        super().__init__(category)


PARAM = re.compile(r"(\w+): (?:(?:Some\()?(-?\d+)\)?|(None))")


def parts(action):
    kind = action["debug"].split(" ", 1)[0]
    return kind, {field: None if none else int(n) for field, n, none in PARAM.findall(action["debug"])}


def card_name(row):
    return normalize_card(row["kind"])


def normalize_card(value):
    # Rust enum disambiguation suffixes from CardId::as_str, not card substitutions.
    norm = name(value)
    if HARD_AUDIT:
        norm = {"feedingfrenzycard": "feedingfrenzy", "jugglingcard": "juggling",
                "barricadecard": "barricade", "juggernautcard": "juggernaut", "infernocard": "inferno",
                "aggressioncard": "aggression"}.get(norm, norm)
    if CEILING1:
        from ceiling1_bindings import CARD_IDS
        norm = CARD_IDS.get(norm, norm)
    if CEILING2:
        norm = {"nostalgiacard":"nostalgia", "feelnopaincard":"feelnopain",
                "helloworldcard":"helloworld", "focusedstrikecard":"focusedstrike",
                "infinitebladescard":"infiniteblades", "parrycard":"parry", "mayhemcard":"mayhem",
                "calamitycard":"calamity", "speedstercard":"speedster"}.get(norm,norm)
    return {"setupstrikecard": "setupstrike", "crueltycard": "cruelty", "stampedecard": "stampede",
            "ragecard": "rage"}.get(norm, norm)


def reward_kind(value):
    return {"cardpick": "card", "cards": "card", "cardreward": "card"}.get(name(value), name(value))


def same_reward(label, official):
    if label is None:
        return False
    token, _, detail = label.partition("/")
    if reward_kind(token) != reward_kind(official["type"]):
        return False
    if not detail:
        return True
    if name(token) == "gold":
        return official["amount"] == int(detail)
    return name(detail) == name(official["id"])


def local_card_match(card, dot):
    return card is not None and dot is not None and card_name(card) == normalize_card(dot["id"]) and card["level"] == dot["level"]


def target_index(board, target):
    if target is None:
        return -1
    return sum(enemy["hp"] > 0 for enemy in board["enemies"][:target])


def legal_target(board, target, official, move):
    if CEILING1:
        from ceiling1_bindings import same_target
        return same_target(board, target, official, move)
    return move["target"] == target_index(board, target)


def compatible(rust, act, official, move, opening):
    kind, f = parts(act)
    verb = move["verb"]
    run, board = rust["run"], rust["board"]
    option = f.get("idx")
    if kind == "Move":
        return verb == "Travel" and move["coords"] == dict(rust["map_moves"]).get(f["col"])
    if kind == "EventChoice":
        if verb != "ChooseOption" or move["kind"] != "EventOption":
            return False
        if run["event"] == "Neow" and rust["step"] == 0:
            desired = name(opening["neow_offers"][option])
            matches = [x for x in official["eventOptions"] or [] if x["Legal"] and name(x["relic"]) == desired]
            return len(matches) == 1 and matches[0]["Index"] == move["Index"]
        desired = name(run["options"][option][0])
        if run["event"] == "SelfHelpBook" and desired == "readback":
            desired = "readtheback"
        if run["event"] == "TheLegendsWereTrue":
            desired = {"findexit": "slowlyfindanexit", "nabmap": "nabthemap"}.get(desired, desired)
        if HARD_AUDIT and run["event"] == "SunkenStatue" and desired == "dive":
            return move["option"] == "SUNKEN_STATUE.pages.INITIAL.options.DIVE_INTO_WATER"
        if CEILING1:
            from ceiling1_bindings import EVENT_KEYS, potion_trade
            if run["event"] == "TheFutureOfPotions":
                return potion_trade(run, option, official, move)
            key = EVENT_KEYS.get((run["event"], desired))
            if key is not None:
                return move["option"] == key
        if HARD_AUDIT and run["event"] == "EndlessConveyor":
            if desired == "observe":
                return move["option"] == "ENDLESS_CONVEYOR.pages.INITIAL.options.OBSERVE_CHEF"
            if desired == "grab":
                effect = run["options"][option][1]
                dish = {"Gain 4 Max HP.": "CAVIAR", "Upgrade a random card.": "SPICY_SNAPPY",
                        "Transform a card.": "JELLY_LIVER", "Gain a random Colorless card.": "FRIED_EEL",
                        "Procure a random potion.": "SUSPICIOUS_CONDIMENT", "Heal 10 HP.": "CLAM_ROLL",
                        "Gain 75 gold.": "GOLDEN_FYSH", "Add Feeding Frenzy to your deck.": "SEAPUNK_SALAD"}.get(effect)
                return dish is not None and move["option"] == "ENDLESS_CONVEYOR.pages.ALL.options." + dish
        # The localization key carries the actual option, not its menu ordinal.
        suffixes = [name(s) for s in (move["option"] or "").split(".")]
        return desired in suffixes
    if kind == "TakeReward":
        wanted = dict(run["rewards"]).get(option)
        if wanted is not None and wanted.startswith("Chest/") and move["kind"] == "TreasureRelic":
            return name(wanted.partition("/")[2]) == name(move["relic"])
        return verb == "ChooseOption" and move["reward"] is not None and move["Index"] == option and same_reward(wanted, move["reward"])
    if kind in {"SkipRewardScreen", "ProceedRewards", "Proceed", "LeaveShop"}:
        return verb == "Proceed"
    if kind in {"ShopBuyCard", "ShopBuyRelic", "ShopBuyPotion"}:
        shop = move.get("shop")
        if verb != "ChooseOption" or shop is None:
            return False
        section = {"ShopBuyCard": "cards", "ShopBuyRelic": "relics", "ShopBuyPotion": "potions"}[kind]
        item, price, *_ = run["shop"][section][option]
        if price != shop["cost"]:
            return False
        if section == "cards":
            return local_card_match(item, shop["card"])
        return name(item) == name(shop["id"])
    if kind == "PickCardReward":
        if option is None:
            return verb == "Skip" or (move["alternative"] or "").lower() == "skip"
        if run["card_reward_bundles"] is not None:
            normalize = normalize_card if CEILING1 else name
            desired = list(map(normalize, run["card_reward_bundles"][option]))
            return verb == "ChooseOption" and bool(move.get("bundle")) and [
                normalize(card["id"]) for card in move["bundle"]] == desired and (
                    not CEILING1 or all(card["level"] == 0 for card in move["bundle"]))
        offer = run["card_reward"][option]
        selection = official["proof"]["selection"]
        card_verb = verb == "PickOfferCard" or (HARD_AUDIT and verb == "SelectCard" and selection is not None
                     and selection["kind"] == "SimpleGridRewards" and selection["MaxSelect"] == 1)
        if CEILING1 and not card_verb and verb == "SelectCard":
            from ceiling1_bindings import neow_offer
            card_verb = neow_offer(run, official, normalize_card)
        if isinstance(offer, str):
            return card_verb and move["entity"] is not None and normalize_card(offer) == normalize_card(move["entity"]["id"])
        if isinstance(offer, list):
            return (card_verb and move["entity"] is not None
                    and normalize_card(offer[0]) == normalize_card(move["entity"]["id"]) and int(offer[1]) == move["entity"]["level"])
        return card_verb and local_card_match(offer, move["entity"])
    if HARD_AUDIT and kind == "GrantDeckCard":
        picker = official["proof"]["selection"]
        return (picker is not None and picker["kind"] == "SimpleGridRewards" and verb == "SelectCard"
                and local_card_match(rust["grant"][option], move["entity"]))
    if kind == "PlayCard":
        target = f.get("target")
        pos = f["hand_idx"]
        return (verb == "PlayCard" and move["hand"] == pos and local_card_match(board["hand"][pos], move["entity"])
                and legal_target(board, target, official, move))
    if kind == "DrinkPotion" or kind == "DiscardPotion" or kind == "UsePotionOutOfCombat":
        src = board if board is not None else run
        i = f["potion_slot"]
        target = f.get("target")
        return (verb == ("DiscardPotion" if kind == "DiscardPotion" else "UsePotion")
                and move["Index"] == src["potion_slots"][i] and name(move["potion"]) == name(src["potions"][i])
                and legal_target(board, target, official, move))
    if kind == "EndTurn":
        return verb == "EndTurn"
    if kind == "CombatResolveChoice":
        chosen = f.get("option")
        if chosen is None:
            return verb in {"ConfirmSelection", "Skip"}
        ref, level, actual, _ = board["choice"]["options"][chosen]
        entity = move["entity"]
        return verb == "SelectCard" and (local_card_match(actual, entity) if actual is not None else
                                         entity is not None and normalize_card(ref) == normalize_card(entity["id"])
                                         and int(level) == entity["level"])
    if kind in {"RemoveDeckCard", "UpgradeDeckCard", "TransformDeckCard", "EnchantDeckCard", "SmithCard"}:
        pos = act["deck_position"]
        deck = run["deck"]
        other = move["deck"]
        if pos is None or verb != "SelectCard" or other < 0 or not local_card_match(deck[pos], move["entity"]):
            return False
        if other == pos:
            return True
        # Advisor may merge indistinguishable adjacent deck copies on the picker.
        # Their removal must leave the same ordered serialized deck. The next gate
        # independently checks the resulting deck, resources and RNG.
        return (kind in {"TransformDeckCard", "RemoveDeckCard"} and deck[pos] == deck[other]
                and deck[:pos] + deck[pos + 1:] == deck[:other] + deck[other + 1:])
    if kind == "ConfirmDeckSelection":
        return verb in {"ConfirmSelection", "Skip", "Cancel"}
    if kind == "RestOption":
        desired = run["rest_options"][option].split(" ", 1)[0]
        desired = {"Rest": "Heal"}.get(desired, desired)
        return verb == "ChooseOption" and move["rest"] is not None and name(desired) == name(move["rest"])
    if kind == "CollectTreasure":
        return verb == "OpenChest"
    if kind == "ProceedFromTreasure":
        return verb == "Proceed"
    return False


def exact_picker(rust, act, official, uid, original_position=None):
    selected = official["proof"]["selection"]
    if not selected or not selected.get("physical"):
        return None
    kind, fields = parts(act)
    if kind in {"RemoveDeckCard", "UpgradeDeckCard", "TransformDeckCard", "EnchantDeckCard", "SmithCard", "ShopRemoveCard"}:
        loc, position = "deck", act["deck_position"]
        if position is None:
            return None
        card = rust["run"]["deck"][position]
        if original_position is not None:
            position = original_position
        matches = [p for p in selected["physical"] if p["deck"] == position]
    elif kind == "CombatResolveChoice" and fields.get("option") is not None:
        option = fields["option"]
        ids = rust["private"].get("choice_uids")
        if not ids or option >= len(ids) or ids[option] not in uid:
            return None
        loc, position = "battle", uid[ids[option]]
        card = rust["board"]["choice"]["options"][option][2]
        matches = [p for p in selected["physical"] if p["card"]["instance"] == position]
    else:
        return None
    if len(matches) != 1 or matches[0]["picked"] or not local_card_match(card, matches[0]["card"]):
        raise Difference("physical_picker_unbound", action=act, location=loc, coordinate=position)
    (member,) = matches
    choices = [o for o in official["proof"]["actions"] if o["verb"] == "SelectCard" and o["Index"] == member["ordinal"]]
    if len(choices) != 1:
        raise Difference("physical_picker_illegal_class", action=act, member=member)
    return {**choices[0], "replay_instance": [loc, position]}


def same_menu(rust, official, opening, uid):
    official_actions = official["proof"]["actions"]
    forward = {}
    for r in rust["menu"]:
        picked = exact_picker(rust, r, official, uid)
        forward[r["id"]] = [picked] if picked else [o for o in official_actions if compatible(rust, r, official, o, opening)]
    inverse = Counter(o["row"] for rows in forward.values() for o in rows)
    selected = official["proof"]["selection"]
    counts = {o["row"]: sum(not p["picked"] and p["ordinal"] == o["Index"] for p in selected["physical"])
              if selected and selected.get("physical") and o["verb"] == "SelectCard" else 1 for o in official_actions}
    if any(len(rows) != 1 for rows in forward.values()) or inverse != counts:
        raise Difference("legal_menu_unbound", rust=rust["menu"], official=official_actions,
                         mapping={k: [a["row"] for a in rows] for k,rows in forward.items()}, physical_counts=counts)
    return {key: rows[0] for key, rows in forward.items()}


def canonical_native(mapping, row, official):
    mapped = [(n, a) for n, a in mapping.items() if a["row"] == row]
    if len(mapped) == 1:
        return mapped[0][0]
    selected = official["proof"]["selection"]
    if mapped and selected and selected.get("physical"):
        ordinal = mapped[0][1]["Index"]
        actual = next(p for p in selected["physical"] if p["ordinal"] == ordinal and not p["picked"])
        candidates = [n for n,a in mapped if a.get("replay_instance") == ["battle", actual["card"]["instance"]]]
        if len(candidates) == 1:
            return candidates[0]
    raise Difference("canonical_select_instance_unbound", row=row, candidates=[n for n,_ in mapped])


def completed_selection_wrapper(rust, official):
    selected = official["proof"]["selection"]
    actions = official["proof"]["actions"]
    if selected is not None and selected["MaxSelect"] > 0 and len(selected["picked"]) == selected["MaxSelect"]:
        neutral_commit = selected["kind"] == "CombatPile" or (HARD_AUDIT and selected["kind"] == "HandDiscard"
                                                               and selected["source"] == "GAMBLERS_BREW")
        if (CEILING2 and selected["kind"] == "Hand" and selected["source"] == "ASHWATER"
                and selected["PromptKey"] == "ASHWATER.selectionScreenPrompt" and selected["MaxSelect"] == 2):
            neutral_commit = True
        if (CEILING2 and selected["kind"] == "Hand" and selected["source"] == "PURITY"
                and selected["PromptKey"] == "PURITY.selectionScreenPrompt" and selected["MaxSelect"] == 3):
            neutral_commit = True
        battle_done = (neutral_commit and rust["board"] is not None
                       and rust["board"]["choice"] is None and len(actions) == 1)
        deck_done = (selected["kind"].startswith("Deck") and rust["board"] is None and not rust["choice_positions"]
                     and all(a["verb"] in {"ConfirmSelection", "Cancel"} for a in actions))
        confirms = [a["row"] for a in actions if a["verb"] == "ConfirmSelection"]
        if (battle_done or deck_done) and len(confirms) == 1:
            return confirms[0]
    return None


def for_tape(rust, official, opening, native, uid):
    action = next((q for q in rust["menu"] if q["id"] == native), None)
    if action is None:
        raise Difference("archived_action_absent", native=native, menu=rust["menu"])
    pick = exact_picker(rust, action, official, uid)
    if pick is not None:
        return pick, True
    options = official["proof"]["actions"]
    rows = [move for move in options if compatible(rust, action, official, move, opening)]
    if len(rows) == 1:
        return rows[0], True
    kind, _ = parts(action)
    if rust["run"]["phase"] == "MapChoice" and not rust["board"]:
        proceed = [o for o in options if o["verb"] == "Proceed" and
                   (official["decision"] == "Rest" and not any(x.get("rest") for x in options)
                    or official["decision"] == "Treasure" and all(x["verb"] in {"Proceed", "DiscardPotion", "UsePotion"}
                                                                  for x in options)
                    or official["decision"] == "Reward" and all(reward_kind(x["reward"]["type"]) == "card"
                                                              for x in options if x.get("reward"))
                    or official["decision"] == "Event" and any(x["IsProceed"] and x["Legal"]
                                                               for x in official["eventOptions"] or []))]
        if len(proceed) == 1:
            return proceed[0], False
    raise Difference("prefix_binding_unavailable", rust_action=action, rust_phase=rust["run"]["phase"],
                     dotnet_phase=official["decision"], official=options, matching=[o["row"] for o in rows],
                     expected_kind=kind)
