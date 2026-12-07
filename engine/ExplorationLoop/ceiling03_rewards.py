"""Translate recorded full-belt potion outcomes through the original game's legal UI."""
from ceiling02_binding import Difference, name, parts, same_reward


class RewardReplay:
    def __init__(self):
        self.declined = set()
        self.card_in_picker = None
        self.skipped_cards = set()

    @staticmethod
    def offers(original):
        return [r for r in (original["proof"].get("rewardOffers") or []) if not r["selected"]]

    @staticmethod
    def key(offer):
        return offer["ordinal"], name(offer["item"]["type"]), name(offer["item"]["id"])

    def take_full_belt(self, rust, original, tape, at, driver, host, frame, test_swap_slot=None):
        if original["decision"] != "Reward" or rust["run"]["phase"] != "Rewards":
            return None
        before = rust["run"]
        if len(before["potions"]) != before["belt_capacity"]:
            return None
        action = next(a for a in rust["menu"] if a["id"] == tape[at])
        kind, options = parts(action)
        label = dict(before["rewards"]).get(options.get("idx"))
        if kind != "TakeReward" or label is None or not label.startswith("Potion/"):
            return None
        index = options["idx"]
        legal = original["proof"]["actions"]
        if any(o["Index"] == index and o.get("reward") and same_reward(label, o["reward"]) for o in legal):
            return None
        matching = [o for o in self.offers(original) if o["ordinal"] == index and same_reward(label, o["item"])]
        if len(matching) != 1 or (test_swap_slot is None and at + 1 == len(tape)):
            raise Difference("full_belt_reward_identity_unbound", potion=label, index=index, matches=matching)
        chosen, = matching
        queued = driver.ask({"action": tape[at]})
        if test_swap_slot is None:
            swap = next((a for a in queued["menu"] if a["id"] == tape[at + 1]), None)
        else:
            opts = [a for a in queued["menu"] if parts(a) == ("PotionSwap", {"discard_slot": test_swap_slot})]
            swap = opts[0] if len(opts) == 1 else None
        if swap is None or parts(swap)[0] != "PotionSwap":
            raise Difference("full_belt_expected_recorded_swap", potion=label, after=queued["menu"])
        slot = parts(swap)[1]["discard_slot"]
        final = driver.ask({"action": swap["id"]})
        rows = []
        if slot is None:
            if final["run"]["potions"] != before["potions"] or final["run"]["potion_slots"] != before["potion_slots"]:
                raise Difference("declining_reward_changed_rust_belt", potion=label)
            self.declined.add(self.key(chosen))
        else:
            # Rust's swap index addresses its compact occupied list. Original uses the actual physical slot.
            physical = before["potion_slots"][slot]
            held = name(before["potions"][slot])
            discards = [o for o in legal if o["verb"] == "DiscardPotion" and o["Index"] == physical
                        and name(o["potion"]) == held]
            if len(discards) != 1:
                raise Difference("full_belt_discard_unbound", potion=label, slot=physical)
            discard, = discards
            frame = host.step(discard)
            after_discard = host.state(frame)
            rows.append(discard["row"])
            after = after_discard["player"]["potions"]
            before_slots = original["player"]["potions"]
            if after != [None if i == physical else p for i, p in enumerate(before_slots)]:
                raise Difference("full_belt_discard_effect_difference", original=after, expected_slot=physical)
            claims = [o for o in after_discard["proof"]["actions"] if o["Index"] == index and o.get("reward")
                      and same_reward(label, o["reward"])]
            if len(claims) != 1:
                raise Difference("full_belt_followup_claim_unbound", potion=label, slot=physical)
            claim, = claims
            frame = host.step(claim)
            rows.append(claim["row"])
        return final, frame, {"potion": label, "reward_index": index, "discard_slot": slot, "dotnet_rows": rows,
                              "native_ids": [tape[at], swap["id"]], "wrapper": "full_belt_recorded_outcome"}

    def close_declined(self, rust, original):
        if not self.declined or original["decision"] != "Reward" or rust["run"]["phase"] == "Rewards":
            return None
        left = {self.key(offer) for offer in self.offers(original)}
        if left != self.declined:
            raise Difference("full_belt_unmatched_unclaimed_rewards", actual=sorted(left), recorded=sorted(self.declined))
        proceeds = [i for i in original["proof"]["actions"] if i["verb"] == "Proceed"]
        if len(proceeds) != 1:
            raise Difference("full_belt_proceed_unbound", left=sorted(left))
        self.declined.clear()
        return proceeds[0]

    def track_card_reward(self, rust, original, action, native):
        kind, params = parts(native)
        if original["decision"] not in {"Reward", "CardReward"}:
            self.card_in_picker = None
            self.skipped_cards.clear()
        if kind == "TakeReward" and action.get("reward") and name(action["reward"]["type"]) == "card":
            selected = [offer for offer in self.offers(original) if offer["ordinal"] == action["Index"]
                        and offer["item"] == action["reward"]]
            if len(selected) == 1:
                self.card_in_picker = self.key(selected[0])
        if kind == "PickCardReward" and rust["run"]["phase"] == "CardReward":
            if (self.card_in_picker and params.get("idx") is None and original["decision"] == "CardReward"
                    and (action.get("alternative") == "Skip" or action["verb"] == "Skip")):
                self.skipped_cards.add(self.card_in_picker)
            self.card_in_picker = None

    def skip_last_gold(self, rust, original, tape, at, driver, host, frame):
        if rust["run"]["phase"] != "Rewards" or original["decision"] != "Reward":
            return None
        action = next(a for a in rust["menu"] if a["id"] == tape[at])
        kind, options = parts(action)
        remaining = rust["run"]["rewards"]
        if kind != "SkipReward" or len(remaining) != 1:
            return None
        slot, label = remaining[0]
        if slot != options["idx"] or not label.startswith("Gold/"):
            return None
        offers = self.offers(original)
        gold = [offer for offer in offers if offer["ordinal"] == slot and same_reward(label, offer["item"])]
        proceeds = [a for a in original["proof"]["actions"] if a["verb"] == "Proceed"]
        if len(gold) != 1 or len(proceeds) != 1:
            return None
        expected = {self.key(gold[0])} | self.skipped_cards | self.declined
        if {self.key(offer) for offer in offers} != expected:
            return None
        final = driver.ask({"action": tape[at]})
        if final["run"]["phase"] == "Rewards" or final["run"]["gold"] != rust["run"]["gold"]:
            raise Difference("skip_final_gold_changed_resources", reward=label, next_phase=final["run"]["phase"])
        frame = host.step(proceeds[0])
        self.skipped_cards.clear()
        self.declined.clear()
        return final, frame, {"wrapper": "skip_last_gold_after_verified_card_decline",
                              "native_id": tape[at], "dotnet_row": proceeds[0]["row"], "unclaimed": offers}
