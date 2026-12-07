"""Observation-only bindings for v0.114.0 historical prefix replay."""
from ceiling01_capture import normalized_id


def verified_dead_slots(encounter):
    # The comparison gate still requires prior physical lineage, zero HP,
    # removal from the official living roster and matching subsequent state.
    return {
        "SNAPPING_JAXFRUIT_NORMAL": {"snappingjaxfruit"},
        "OVERGROWTH_CRAWLERS": {"fuzzywurmcrawler"},
        "SEAPUNK_NORMAL": {"calcifiedcultist"},
        "FLYCONID_NORMAL": {"flyconid"},
        "RUBY_RAIDERS_NORMAL": {"bruterubyraider", "trackerrubyraider"},
        "SLITHERING_STRANGLER_NORMAL": {"snappingjaxfruit"},
    }.get(encounter, set())


def public_potion_offers(frame):
    from spire.schema import ItemZone, OptionCol, OptionKind, PotionCol, RefCategory, RefCol, Table

    potions = frame.table(Table.POTIONS)
    refs = frame.table(Table.REFS)
    owned = sorted((int(p[PotionCol.SLOT]), int(p[PotionCol.POTION_ID])) for p in potions
                   if p[PotionCol.ZONE] == ItemZone.OWNED)
    offers = {}
    for index, option in enumerate(frame.table(Table.OPTIONS)):
        if option[OptionCol.KIND] != OptionKind.EVENT_OPTION:
            continue
        position = int(option[OptionCol.POS])
        offset, count = int(option[OptionCol.REF_OFF]), int(option[OptionCol.REF_CNT])
        typed = [r for r in refs[offset:offset + count] if r[RefCol.CATEGORY] == RefCategory.POTION
                 and r[RefCol.OWNER_TABLE] == Table.OPTIONS and r[RefCol.OWNER_ROW] == index
                 and r[RefCol.ENT_TABLE] == Table.POTIONS]
        if len(typed) != 1 or position >= len(owned) or position < 0:
            continue
        reference, = typed
        offer_index = int(reference[RefCol.ENT_ROW])
        if not 0 <= offer_index < len(potions):
            continue
        potion = potions[offer_index]
        slot, owned_id = owned[position]
        # The pinned original generates buttons in occupied physical belt order.
        # Also require the official public hover model and the owned model to agree.
        if (potion[PotionCol.ZONE] == ItemZone.OFFER and potion[PotionCol.SLOT] == position
                and potion[PotionCol.POTION_ID] == reference[RefCol.VOCAB_ID] == owned_id):
            offers[position] = {"physical_slot": slot, "vocab_id": owned_id}
    return offers


def potion_trade(run, option, official, move):
    if option is None or move["option"] != "THE_FUTURE_OF_POTIONS.pages.INITIAL.options.POTION":
        return False
    option_id = run["options"][option][0]
    if not option_id.startswith("trade_"):
        return False
    held = int(option_id.removeprefix("trade_"))
    if not 0 <= held < len(run["potions"]):
        return False
    slot = run["potion_slots"][held]
    observed = official.get("wire_potion_trades", {}).get(move["Index"])
    belt = official["player"]["potions"]
    return (observed is not None and observed["physical_slot"] == slot and 0 <= slot < len(belt)
            and belt[slot] is not None and normalized_id(belt[slot]) == normalized_id(run["potions"][held]))


def same_target(board, target, official, move):
    if target is None:
        return move["target"] == -1
    targets = official.get("audited_enemy_targets")
    if targets is None:
        return move["target"] == sum(enemy["hp"] > 0 for enemy in board["enemies"][:target])
    return target in targets and targets[target] == move["target"]


EVENT_KEYS = {
    ("JungleMazeAdventure", "solo"): "JUNGLE_MAZE_ADVENTURE.pages.INITIAL.options.SOLO_QUEST",
    ("JungleMazeAdventure", "join"): "JUNGLE_MAZE_ADVENTURE.pages.INITIAL.options.JOIN_FORCES",
    ("LuminousChoir", "reach"): "LUMINOUS_CHOIR.pages.INITIAL.options.REACH_INTO_THE_FLESH",
    ("LuminousChoir", "tribute"): "LUMINOUS_CHOIR.pages.INITIAL.options.OFFER_TRIBUTE",
    ("SelfHelpBook", "readentire"): "SELF_HELP_BOOK.pages.INITIAL.options.READ_ENTIRE_BOOK",
}

CARD_IDS = {
    "demonformcard": "demonform", "colossuscard": "colossus", "flamebarriercard": "flamebarrier",
    "onetwopunchcard": "onetwopunch", "hellraisercard": "hellraiser", "rupturecard": "rupture",
    "countdowncard": "countdown", "hiddenrootscard": "hiddenroots", "drumofbattlecard": "drumofbattle",
    "viciouscard": "vicious", "darkembracecard": "darkembrace",
}


def neow_offer(run, official, name):
    selection = official["proof"]["selection"]
    if official["room"] != "NEOW" or selection is None or selection["kind"] != "ChooseACard":
        return False
    if selection["PromptKey"] != "CHOOSE_CARD_HEADER" or selection["MaxSelect"] != 1:
        return False
    offers = run["card_reward"]
    return (all(isinstance(card, list) and len(card) == 2 for card in offers)
            and [(name(k), int(up)) for k, up in offers] ==
            [(name(card["id"]), card["level"]) for card in selection["options"]])
