"""Read-only construction growth logs for the two unmodified source policies."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from time import perf_counter, time_ns
import sys

from ceiling02_binding import normalize_card, parts
from ceiling02_pair import JsonPipe
from ceiling02_paths import OUT, RAW, artifact, checked, pin, read, save

ROOMS = {"Event":"event", "Shop":"shop", "Rest":"rest", "RestSite":"rest", "Treasure":"treasure",
         "RemoveDeckCard":"event", "TransformDeckCard":"event", "EnchantDeckCard":"event"}


def item(value):
    return "".join(c for c in (value or "").lower() if c.isalnum())


def inventory(state, managed):
    if managed:
        run = state["player"]
        return {"hp": run["hp"], "max_hp": run["maxHp"], "gold": run["Gold"],
                "deck": [(normalize_card(c["id"]), c["upgrade"]) for c in run["deck"]],
                "relics": list(map(item, run["relics"])), "potions": [item(p) for p in run["potions"] if p is not None]}
    run = state["run"]
    return {"hp": run["hp"], "max_hp": run["max_hp"], "gold": run["gold"],
            "deck": [(normalize_card(c["kind"]), c["level"]) for c in run["deck"]],
            "relics": [item(r) for r,_ in run["relics"]], "potions": list(map(item, run["potions"]))}


def rust_battle(state):
    return state["private"]["encounter"] if state.get("board") and state["private"]["ended"] is None else None


def managed_battle(state):
    room = state.get("room")
    if not room or state["player"].get("piles") is None:
        return None
    category = ("Boss" if room.endswith("_BOSS") else "Elite" if room.endswith("_ELITE") else
                "Special" if room.endswith("_EVENT_ENCOUNTER") else "Normal")
    return room, category


class Growth:
    def __init__(self, managed):
        self.managed = managed
        self.last = None
        self.steps = []
        self.visits = set()
        self.stats = Counter()
        self.battle = None
        self.rewards = {}
        self.open_pack = None

    def observe(self, state, action=None, root=False):
        managed = self.managed
        values = inventory(state, managed)
        floor, phase = (state["floor"], state["decision"]) if managed else (state["run"]["floor"], state["run"]["phase"])
        encounter = managed_battle(state) if managed else rust_battle(state)
        if root or encounter is None:
            if self.battle is not None:
                self.stats["combat_loss_before_boss"] += self.battle[1] - values["hp"]
                self.battle = None
        elif self.battle is None:
            ident, room, *_ = encounter
            self.battle = ident, values["hp"]
            self.visits.add((floor, {"Elite":"elite", "Weak":"ordinary", "Normal":"ordinary", "Special":"event_combat"}.get(room, room)))
        if phase in ROOMS:
            self.visits.add((floor, ROOMS[phase]))

        if action is not None:
            self.action(state, action, floor, phase)
        changed = {k:v for k,v in values.items() if self.last is None or self.last[k] != v}
        if changed or action is not None:
            self.steps.append({"floor": floor, "phase": phase, "combat": encounter,
                               "delta": changed, "action": action, "boss_entry": root})
        self.last = values

    def action(self, state, action, floor, phase):
        if self.managed:
            verb, typ, index = action["verb"], action["kind"], action["Index"]
            proof = state["proof"]
            if verb == "UsePotion":
                self.stats["potions_used_before_boss"] += 1
            if verb == "DiscardPotion":
                self.stats["potions_discarded_before_boss"] += 1
            if action.get("rest") and item(action["rest"]) in {"rest", "heal"}:
                self.stats["rests"] += 1
            selection = proof.get("selection")
            if verb == "ConfirmSelection" and selection:
                picks = len(selection["picked"])
                if selection["kind"] == "DeckUpgrade":
                    self.stats["explicit_upgrades"] += picks
                if selection["kind"] == "DeckRemoval":
                    self.stats["explicit_removals"] += picks
            if phase == "Reward":
                for offered in proof.get("rewardOffers") or []:
                    if item(offered["item"]["type"]) == "card" and state.get("room"):
                        self.rewards.setdefault((floor, state["room"], offered["ordinal"]), False)
                if action.get("reward") and item(action["reward"]["type"]) == "card":
                    key = (floor, state["room"], index)
                    self.open_pack = key if key in self.rewards else None
            if phase == "CardReward" and self.open_pack is not None:
                if verb == "PickOfferCard":
                    self.rewards[self.open_pack] = True
                self.open_pack = None
        else:
            kind, fields = parts(action)
            run = state["run"]
            if kind in {"DrinkPotion", "UsePotionOutOfCombat"}:
                self.stats["potions_used_before_boss"] += 1
            if kind == "DiscardPotion":
                self.stats["potions_discarded_before_boss"] += 1
            if kind == "RestOption" and item(run["rest_options"][fields["idx"]].split()[0]) in {"rest", "heal"}:
                self.stats["rests"] += 1
            if kind in {"SmithCard", "UpgradeDeckCard"}:
                self.stats["explicit_upgrades"] += 1
            if kind in {"RemoveDeckCard", "ShopRemoveCard"}:
                self.stats["explicit_removals"] += 1
            if phase == "Rewards":
                for index, offer in run["rewards"]:
                    if item(offer.split("/")[0]) in {"card", "cardreward", "cardpick"}:
                        self.rewards.setdefault((floor, index), False)
                if kind == "TakeReward":
                    key = floor, fields["idx"]
                    self.open_pack = key if key in self.rewards else None
            if kind == "PickCardReward" and self.open_pack is not None:
                if fields["idx"] is not None:
                    self.rewards[self.open_pack] = True
                self.open_pack = None

    def result(self):
        for _, room in self.visits:
            self.stats[room+"_visits"] += 1
        self.stats["card_slates_taken"] = sum(self.rewards.values())
        self.stats["card_slates_skipped"] = len(self.rewards) - self.stats["card_slates_taken"]
        return {"inventory": self.last, "metrics": dict(self.stats), "growth": self.steps}


def rust_profile(row, directory):
    tape = read(checked(row["tape"])[0])
    world = tape.get("world")
    if not world:
        raise ValueError("No native JB source tape")
    auditor = checked(artifact("build-auditor-plating.json")["binary"])[0]
    growth = Growth(False)
    directory.mkdir(parents=True)
    with JsonPipe([auditor], directory/"rust.stderr.log", os.environ.copy()) as rust:
        state = rust.ask({"seed": row["seed"]})
        boss_indices = [x["step"] for x in world["act1_rooms"] if x["room"] == "Boss"]
        cap = boss_indices[0] if boss_indices else len(world["tape"])
        for native in world["tape"][:cap]:
            chosen, = [a for a in state["menu"] if a["id"] == native]
            kind, fields = parts(chosen)
            trimmed = {**chosen}
            if kind == "RestOption":
                trimmed["rest_kind"] = state["run"]["rest_options"][fields["idx"]]
            growth.observe(state, trimmed)
            state = rust.ask({"action": native})
            if state.get("error"):
                raise ValueError(state)
        growth.observe(state, root=bool(boss_indices))
    return growth.result()


def official_profile(row, _):
    record = read(checked(row["tape"])[0])
    proof, = [a for a in row["assets"] if a["path"].endswith("/sn/official.private.jsonl")]
    path = checked(proof)[0]
    growth = Growth(True)
    with path.open(encoding="utf8") as rows:
        for move, line in zip(record["steps"], rows):
            state = json.loads(line)
            assert state["decision"] == move["decision"]
            growth.observe(state, move["action"])
        if row["end"]["status"] == "boss_entrance":
            line = next(rows)
            growth.observe(json.loads(line), root=True)
        elif row["end"]["status"] == "death":
            if growth.battle is not None:
                growth.stats["combat_loss_before_boss"] += growth.battle[1]
    return growth.result()


def run(origin, which):
    src = read(OUT / f"{origin.lower()}-{which}.json")
    profiler = {"JB": rust_profile, "SN": official_profile}[origin]
    dest = RAW/"construction"/origin/which/str(time_ns())
    dest.mkdir(parents=True)
    begun = perf_counter()

    def summarize(row):
        directory = dest/str(row["seed"])
        try:
            result = profiler(row, directory)
        except Exception as exc:
            return {"seed": row["seed"], "status": "construction_error", "error": type(exc).__name__+": "+str(exc)[:800]}
        path = directory/"construction.private.json.gz"
        save(path, result)
        return {"seed":row["seed"], "status":row["end"]["status"], "encounter":row["end"].get("encounter"),
                "source_certified":row["cold_verified"], "ledger":pin(path),
                "inventory":result["inventory"], "metrics":result["metrics"]}

    with ThreadPoolExecutor(4 if origin=="JB" else 2) as pool:
        results = list(pool.map(summarize, src["results"]))
    save(OUT/f"construction-{origin.lower()}-{which}.json", {"wall_s":perf_counter()-begun,"results":results})


if __name__ == "__main__":
    run(*sys.argv[1:])
