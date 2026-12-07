"""Match original UI transactions that Rust represents as a different number of steps."""
from ceiling02_binding import Difference, exact_picker, local_card_match, parts


def legal_at(state, native):
    action = next((a for a in state["menu"] if a["id"] == native), None)
    if action is None:
        raise Difference("prefix_transaction_native_action_missing", id=native, menu=state["menu"])
    return action


def translate(state, original, tape, at, driver, host, frame):
    first = legal_at(state, tape[at])
    kind, _ = parts(first)
    if kind == "ShopRemoveCard" and original["decision"] == "Shop":
        return shop_remove(state, original, tape, at, driver, host, frame, first)
    selection = original["proof"]["selection"]
    if not selection or selection["picked"] or selection["MinSelect"] != 2 or selection["MaxSelect"] != 2:
        return None
    morphic = kind == "TransformDeckCard" and selection["kind"] == "DeckTransform" and selection["source"] == "MORPHIC_GROVE"
    cheese = (kind == "GrantDeckCard" and selection["kind"] == "SimpleGridRewards"
              and selection["PromptKey"] == "ROOM_FULL_OF_CHEESE.pages.GORGE.selectionScreenPrompt")
    if not (morphic or cheese):
        return None
    if at + 2 > len(tape):
        raise Difference("outside_batch_prefix_incomplete", kind=kind)
    original_positions = list(range(len(state["run"]["deck"])))
    receipts = []
    for native in tape[at:at + 2]:
        action = legal_at(state, native)
        action_kind, args = parts(action)
        if action_kind != kind:
            raise Difference("outside_batch_action_unexpected", expected=kind, action=action)
        if morphic:
            rust_slot = action["deck_position"]
            original_slot = original_positions[rust_slot]
            if original_slot is None:
                raise Difference("morphic_rust_targets_new_card", action=action)
            pick = exact_picker(state, action, original, {}, original_position=original_slot)
            original_positions.pop(rust_slot)
            original_positions.append(None)
        else:
            wanted = state["grant"][args["idx"]]
            matches = [a for a in original["proof"]["actions"] if a["verb"] == "SelectCard" and local_card_match(wanted, a["entity"])]
            pick = matches[0] if len(matches) == 1 else None
        if pick is None:
            raise Difference("outside_batch_physical_card_unbound", action=action)
        frame = host.step(pick, force=True)
        state = driver.ask({"action": native})
        original = host.state(frame)
        receipts.append({"dotnet_row": pick["row"], "instance": pick.get("replay_instance"),
                         "native_id": native, "deck_after_rust": len(state["run"]["deck"])})
    result = {"wrapper": "morphic_deferred_transform" if morphic else "cheese_two_card_grant", "picks": receipts}
    return state, frame, 2, result


def shop_remove(state, original, tape, at, driver, host, frame, action):
    charge = state["run"]["shop"]["removal_cost"]
    choices = [o for o in original["proof"]["actions"] if o.get("shop") and o["shop"]["type"] == "MerchantCardRemovalEntry"
               and o["shop"]["cost"] == charge]
    if len(choices) != 1:
        raise Difference("shop_remove_fee_unbound", charge=charge, matches=choices)
    purchase, = choices
    frame = host.step(purchase)
    picker = host.state(frame)
    if not picker["proof"]["selection"] or picker["proof"]["selection"]["kind"] != "DeckRemoval":
        raise Difference("shop_missing_exact_removal_picker", original=picker["decision"])
    card = exact_picker(state, action, picker, {})
    if card is None:
        raise Difference("shop_removal_card_unbound", action=action)
    frame = host.step(card, force=True)
    after = driver.ask({"action": tape[at]})
    return after, frame, 1, {"wrapper": "shop_buy_then_remove", "pays": charge, "dotnet_rows": [purchase["row"], card["row"]],
                              "deck_position": action["deck_position"], "native_ids": [tape[at]]}
