"""Run the new arms through the existing actor, value and native proof interfaces."""

import hashlib

from contract import ASSET, EXE, OUT, PREV, PREV_RAW, RAW, SPLITS, check_worlds, read, sha
import rollouts as previous
from rollouts import Organizer, Scorer, j, menu_data, p

previous.RAW = RAW
p.native.LOG = p.wire.LOG = RAW
p.worlds.DATA = RAW / "roots"
p.worlds.SPLITS = SPLITS


class FrozenScores(Organizer):
    def __call__(self, obs, request):
        assert request["mode"] == "12E" and "uids" not in obs and "enemy_ids" not in obs
        hand, enemies = len(obs["board"]["hand"]), len(obs["board"]["enemies"])
        u, joint, target, order, key, enemy, query, prior_card, prior_enemy = self.signals(obs)
        return dict(use_score=u[:hand].tolist(), joint=joint[:hand, :hand].tolist(), target=target[:hand, :enemies].tolist(),
                    order=order[:hand, :hand].tolist(), set_key=key[:hand].tolist(), enemy_key=enemy[:enemies].tolist(),
                    previous_query=query[:hand].tolist(), previous_card=prior_card[:hand].tolist(), previous_enemy=prior_enemy[:enemies].tolist())


class Policy(Scorer):
    def __init__(self):
        super().__init__()
        self.contract = read(OUT / "protocol.json")
        self.organizer = FrozenScores(ASSET / self.contract["frozen"]["actor"]["path"])
        self.open_curve_pin = read(PREV/'protocol.json')['frozen']['base_probe']

    def policy(self, arm):
        if arm == "U":
            return EXE, self.outer, self.value, self.organizer
        return super().policy(arm)

    def run_arm(self, arm, jobs, cap=40, detail=False):
        check_worlds(jobs)
        if arm == 'O':
            return self.open_curve(jobs,cap,detail),{},[]
        if arm in ("J", "R"):
            build = read(OUT / "build.json")["executable"]
            stamp = (EXE.stat().st_mtime_ns, EXE.stat().st_size)
            if getattr(self, "exe_stamp", None) != stamp:
                assert sha(EXE) == build["sha256"]
                self.exe_stamp = stamp
            # The REP-12E dispatcher is selected explicitly. No other dispatcher runs on these jobs.
            return self.run("U", [dict(q, rep12e=arm) for q in jobs], cap, detail)
        assert arm in ("A", "K")
        return self.run(arm, jobs, 32, detail)

    def open_curve(self,jobs,cap,detail):
        exe=ASSET/self.open_curve_pin['path']
        if not getattr(self,'open_curve_verified',False):
            assert sha(exe)==self.open_curve_pin['sha256']
            self.open_curve_verified=True
        judge=p.Judge(self.value,0.,detail)
        tasks=[dict(q,open=True,search=True,probe=False,transition_limit=cap) for q in jobs]
        output=p.sim(tasks,exe,self.outer,judge)
        scores=iter(judge.rows)
        for world in output:
            for menu in world['search_log']:
                assert menu['stats']['steps']<=cap
                if 'chosen' in menu or 'score_only' in menu:
                    row=next(scores)
                    assert row['chosen']==menu.get('chosen',menu.get('score_only'))
                    menu['scored']=row
        assert next(scores,None) is None
        return output


def new_roots(split, worlds):
    p.worlds.baseline(split, worlds)
    result = p.worlds.roots(split, worlds)
    assert len({q["seed"] for q, _ in result}) == worlds
    return result


def archived_dev():
    original = p.load(PREV_RAW / "diagnosis-cross-tapes.json.gz")["A"]
    wanted = [(r["world"], r["entry_step"]) for r in original]
    saved = p.worlds.DATA, p.worlds.SPLITS
    try:
        p.worlds.DATA = PREV_RAW / "roots"
        p.worlds.SPLITS = {"dev": (4291100000, 80)}
        roots = p.worlds.roots("dev", 40)
    finally:
        p.worlds.DATA, p.worlds.SPLITS = saved
    lookup = {(q["seed"], len(q["prefix"])): (q, f) for q, f in roots}
    assert len(wanted) == 279 and len(set(wanted)) == len(wanted)
    return [lookup[key] for key in wanted]


def endpoint_signature(value):
    return hashlib.sha256(j.dumps(value, option=j.OPT_SORT_KEYS)).hexdigest()


def verify_battles(jobs, outcomes):
    forced = []
    for q, world in zip(jobs, outcomes, strict=True):
        fight, = world["settled"]
        actions = [x[1] for x in fight["actions"]]
        for menu in world["search_log"]:
            if "chosen" in menu:
                chosen = menu["options"][menu["chosen"]]
                start = menu["step"]
                end = start + len(chosen["actions"])
                assert actions[start:end] == chosen["actions"], (q["seed"],start)
                if chosen["end"].get("terminal"):
                    assert end == len(actions) and chosen["end"]["hp"] == fight["hp"]
                else:
                    assert (end - 1, chosen["end"]) in [(i[0], i[1]) for i in fight["cs"]]
        forced.append(dict(q, force=actions, search=False, open=True, detail=False))
    audited = p.sim(forced, p.wire.TEACH)
    for a, b in zip(outcomes, audited, strict=True):
        left, = a["settled"]
        right, = b["settled"]
        fields = ("hp", "win", "potions", "cs", "after", "entry", "enc")
        assert all(left[k] == right[k] for k in fields), (a["world"], fields)
        assert [m[1] for m in left["actions"]] == [m[1] for m in right["actions"]]
