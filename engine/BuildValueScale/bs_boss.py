"""Continuous six-Boss target. Only the main native opening combatants count."""
from collections import Counter

BOSSES = {"VANTOM_BOSS": ("Vantom",), "CEREMONIAL_BEAST_BOSS": ("CeremonialBeast",),
          "THE_KIN_BOSS": ("KinPriest", "KinFollower", "KinFollower"),
          "LAGAVULIN_MATRIARCH_BOSS": ("LagavulinMatriarch",), "SOUL_FYSH_BOSS": ("SoulFysh",),
          "WATERFALL_GIANT_BOSS": ("WaterfallGiant",)}


def progress(encounter, opening, ending, win):
    required = Counter(BOSSES[encounter])
    main = [(name, hp, cap) for name, hp, cap in opening if name in required]
    assert Counter(x[0] for x in main) == required and all(0 < hp <= cap for _,hp,cap in main), opening
    if win:
        return 1.
    closing = [(name, hp, cap) for name, hp, cap in ending if name in required]
    assert not Counter(x[0] for x in closing)-required, ending
    assert all(cap > 0 and 0 <= hp <= cap for _, hp, cap in closing), ending
    giant = encounter == "WATERFALL_GIANT_BOSS"
    if giant and any(cap == 999_999_999 for _, _, cap in closing):
        return .90
    value = max(0., min(1., 1-sum(h for _,h,_ in closing)/sum(h for _,_,h in main)))
    return .90*value if giant else min(.999, value)


def recover_legacy_boss(assay):
    """Accept an old physical result, with or without an already assigned Z."""
    if not assay or not assay.get("verified"):
        return None
    launch, proof = assay["entry"], assay["actual_proof"]
    assert proof["status"] == "verified" and proof["outer_root"] == launch
    assert proof["hp"] == assay["hp"] and proof["win"] == assay["win"]
    roster = launch["boss_roster"]
    enc = launch["encounter"]
    # The prior exporter did not distinguish friendly Wuppy from enemies.
    # Its only accepted extra opening creature is this known ally.
    assert all(name in BOSSES[enc] or name == "Wuppy" for name, _, _ in roster), roster
    target = progress(enc, roster, proof.get("ov_enemies", ()), assay["win"])
    if "z" in assay:
        assert abs(assay["z"]-target) < 1.e-12, (assay["z"], target)
    return target


def verified_boss(enc, root, ending, win):
    first = root["bs_roster"]
    assert len({uid for uid,*_ in first}) == len(first)
    if not win:
        assert [(i,n) for i,n,*_ in first] == [(i,n) for i,n,*_ in ending]
    return progress(enc, [p[1:] for p in first], [p[1:] for p in ending], win)
