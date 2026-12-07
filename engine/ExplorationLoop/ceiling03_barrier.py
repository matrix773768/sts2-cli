"""Witness that actual reveals are legal while the O96 public-belief branch stops."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import sys
from time import time_ns

from ceiling01_capture import dependencies
from ceiling02_binding import Difference, parts
from ceiling02_pair import run_tape, summarize
from ceiling02_paths import CEILING1, CEILING03, OUT, RAW, checked, pin, read, save


RECORDED_CASES = {"LAGAVULIN_MATRIARCH_BOSS": ("PlayCard", "Discovery"),
                  "SOUL_FYSH_BOSS": ("PlayCard", "InfernalBlade"),
                  "THE_KIN_BOSS": ("DrinkPotion", "DistilledChaos")}


def probe(rust, host, state, frame, mapping, gate, requirement):
    matches = []
    for move in state["menu"]:
        kind, fields = parts(move)
        if kind != requirement[0]:
            continue
        identity = (state["board"]["hand"][fields["hand_idx"]]["kind"] if kind == "PlayCard"
                    else state["board"]["potions"][fields["potion_slot"]])
        if identity == requirement[1]:
            matches.append(move["id"])
    if len(matches) != 1:
        raise Difference("reveal_menu_unbound", required=requirement, available=matches)
    (native,) = matches
    before = host.state(frame)
    blind = [rust.ask({"probe": [native], "salt": salt}) for salt in (117, 3907)]
    row = mapping[native]["row"]
    # Execute the same legal physical action on both original engines after the blindfolded tests.
    frame = host.step(mapping[native], force=True)
    after = host.state(frame)
    actual = rust.ask({"action": native})
    gate.compare(actual, after)
    seen = "none"
    if after["proof"]["selection"]:
        seen = "native_selection"
    elif before["runRng"] != after["runRng"]:
        seen = "rng_advanced"
    stopped = len({b.get("status") for b in blind}) == 1 and blind[0]["status"] in ("rep12-chance", "rep12-draw")
    return {"status": "barrier_verified" if stopped and seen != "none" else "barrier_unresolved",
            "action": requirement, "native_id": native, "original_row": row, "blindfolded": blind,
            "original_boundary": after["decision"], "reveal": seen, "actual_state_aligned": True}


def run():
    dependencies()
    plan = read((CEILING03 if CEILING1 else OUT) / "pilot-plan.json")
    entries = read(checked(plan["upstream"])[0])
    batch = RAW / "barriers" / str(time_ns())
    batch.mkdir(parents=True)

    def one(entry):
        dest = batch / entry["id"]
        requirement = RECORDED_CASES[entry["encounter"]]
        outcome = run_tape(entry, dest, "jb", inspect_root=partial(probe, requirement=requirement))
        return {"id": entry["id"], "encounter": entry["encounter"], "result": summarize(outcome),
                "assets": [pin(p) for p in dest.iterdir() if p.is_file()]}

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(one, (x for x in entries if x["encounter"] in RECORDED_CASES)))
    save(OUT / "random-barriers.json", {"requested": len(rows), "verified": sum(r["result"]["status"] == "barrier_verified" for r in rows),
                                       "records": rows})


def reward_swap(rust, host, state, frame, _, gate, original_action):
    from ceiling03_rewards import RewardReplay
    before = host.state(frame)
    result = RewardReplay().take_full_belt(state, before, [original_action], 0, rust, host, frame, test_swap_slot=0)
    if result is None:
        raise Difference("expected_full_belt_at_fixed_checkpoint", phase=before["decision"])
    after, frame, sequence = result
    original = host.state(frame)
    gate.compare(after, original)
    return {"status": "full_belt_swap_verified", "action_sequence": sequence,
            "before_original_slots": before["player"]["potions"], "after_original_slots": original["player"]["potions"],
            "after_rust_slots": after["run"]["potions"], "after_rewards_original": RewardReplay.offers(original)}


def reward():
    dependencies()
    plan = read(OUT / "pilot-plan.json")
    entries = read(checked(plan["upstream"])[0])
    entry, = [e for e in entries if e["encounter"] == "THE_KIN_BOSS"]
    where = RAW / "potion-swap" / str(time_ns())
    checkpoint = 19  # 0.2's archived first full-belt Stable Serum offer.
    outcome = run_tape(entry, where, "jb", inspect_root=partial(reward_swap, original_action=entry["original_tape"][checkpoint]),
                       checkpoint=checkpoint)
    ledger = {"id": entry["id"], "original_checkpoint": checkpoint, "status": outcome["status"],
              "result": summarize(outcome), "assets": [pin(p) for p in where.iterdir() if p.is_file()]}
    ledger["result"].pop("prefix", None)
    save(OUT / "potion-swap.json", ledger)


if __name__ == "__main__":
    reward() if sys.argv[1:] == ["--full-belt"] else run()
