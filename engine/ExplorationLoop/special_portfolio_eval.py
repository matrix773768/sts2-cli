"""Evaluate shared and encounter-routed O96 under independently replayed battles."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import fmean
from time import perf_counter, perf_counter_ns, time

import numpy as np

import loop1_eval
import night_portfolio_eval as accepted_eval
import night_portfolio_runtime as runtime
from pipeline import Lane, p
from shared_battle import original
from special_portfolio_paths import ASSET, ENCOUNTERS, JB, NIGHT, OUT, RAW, checked, cutoff, read, save

WORKERS = 12
CHUNK = 4
ARMS = ("General", "Specialist-12")


def choose_weight(policy, job):
    if job["room"] not in ("Elite","Boss") or policy["arm"] == JB:
        return policy["base"]
    if policy["arm"] == "General":
        return policy["weights"]["all"]
    return policy["weights"][job["enc"]]


class Routed(runtime.Runtime):
    def __init__(self, teacher):
        super().__init__(teacher)
        self.states = {}
        self.active = None
        self.policy = None
        self.policies["student"] = Lane("O96","compact")

    def play(self,job,name,engine="conditional"):
        if name != "student":
            return super().play(job,name,engine)
        ref = choose_weight(self.policy,job)
        sha = ref["sha256"]
        fetch = switch = 0
        if sha not in self.states:
            tick = perf_counter_ns()
            payload = p.torch.load(checked(ref)[0],map_location="cpu",weights_only=False)
            if ref != self.policy["base"]:
                encounter = "all" if self.policy["arm"]=="General" else job["enc"]
                assert (payload["arm"],payload["encounter"],payload["dose"]) == (
                    self.policy["arm"],encounter,self.policy["dose"])
            self.states[sha] = payload["model"]
            fetch = perf_counter_ns()-tick
        was_switched = sha != self.active
        if was_switched:
            tick = perf_counter_ns()
            self.policies["student"].sc.model.load_state_dict(self.states[sha],strict=True)
            self.active = sha
            switch = perf_counter_ns()-tick
        w,m,t = super().play(job,name,engine)
        if len(w["settled"]) == 1:
            assert w["settled"][0]["enc"] == job["enc"]
        return w,m,dict(t, checkpoint_load_ns=fetch, weight_switch_ns=switch, weight_switches=int(was_switched),
                        checkpoint_loads=int(fetch!=0))


def prepare(policy):
    runtime.LIVE.policy = policy


def start():
    runtime.RAW = runtime.accepted.RAW = accepted_eval.RAW = RAW
    runtime.LIVE = Routed(read(NIGHT / "teachers.json"))
    Finalize(None,runtime.LIVE.close,exitpriority=20)
    accepted_eval.load = prepare
    p.torch.set_num_threads(1)


def identity_probe(arg):
    job, base = arg
    rt = runtime.LIVE
    rt.policy = dict(arm="Specialist-12",base=base,weights={name:base for name in ENCOUNTERS})
    w, menus, _ = rt.play(job,"student","reference")
    old, compare, _ = rt.play(job,JB,"reference")
    exact = runtime.accepted.fingerprint(w,menus)
    assert exact == runtime.accepted.fingerprint(old,compare)
    actions = [a[1] for a in w["settled"][0]["actions"]]
    replay, = p.sim([dict(job,open=True,search=False,force=actions)],ASSET/rt.plan["physical"]["path"])
    assert replay["settled"] == w["settled"] and replay["hash"] == w["hash"]
    return dict(encounter=job["enc"], seed=job["seed"], scores=exact["score"], actions=exact["tape"],
                menus=exact["menus"], physical=exact["physical"], verified=True)


def measure(rows,baseline):
    out = loop1_eval.partitions(rows,baseline,"Hard")
    by_enc = {r:[] for r in ENCOUNTERS}
    for r in rows:
        by_enc[r["fight"]["enc"]].append(r)
    for name,group in by_enc.items():
        if group:
            out[name] = loop1_eval.measure(group,baseline,False)
    if all(by_enc.values()):
        out["equal_encounter"] = equal_encounter(rows,baseline,out)
    return out


def equal_encounter(rows, baseline, metrics):
    world = {w:i for i,w in enumerate(sorted({r["seed"] for r in rows}))}
    encs = {e:i for i,e in enumerate(ENCOUNTERS)}
    gain = np.zeros((len(world),len(encs)))
    count = np.zeros_like(gain)
    for r in rows:
        k = world[r["seed"]],encs[r["fight"]["enc"]]
        gain[k] += r["hp"]-baseline[loop1_eval.key(r)]["hp"]
        count[k] += 1
    rng = np.random.default_rng(154021)
    keep = []
    for _ in range(20):
        x = rng.integers(0,len(world),size=(150,len(world)))
        n = count[x].sum(axis=1)
        ok = (n>0).all(axis=1)
        keep.extend((gain[x[ok]].sum(axis=1)/n[ok]).mean(axis=1))
    return dict(n=len(rows), worlds=len(world), gain=float(np.mean(gain.sum(axis=0)/count.sum(axis=0))),
                ci95=np.quantile(keep,[.025,.975]).tolist() if keep else None,
                **{k:fmean(metrics[e][k] for e in ENCOUNTERS) for k in ("loss","base_loss","win","potions")})


def run_panel(pool, kind, policy, entries):
    t = perf_counter()
    name,dose = policy["arm"],policy["dose"]
    envelope = OUT / f"battle-{kind}-{name}-{dose:02}.json"
    if envelope.is_file():
        cached = read(envelope)
        assert cached["policy"] == policy and cached["expected"] == len(entries)
        if cached["verified"] == len(entries) or cached["failures"]:
            return cached
    refs = []
    failures = []
    rows = []
    for k in range(0,len(entries),CHUNK*WORKERS):
        if time()+65 >= cutoff("eval"):
            break
        work = [(kind,name,dose,"Hard",i//CHUNK,policy,entries[i:i+CHUNK])
                for i in range(k,min(k+CHUNK*WORKERS,len(entries)),CHUNK)]
        for ref,result in pool.map(accepted_eval.shard,work):
            refs.append(ref)
            batch = read(checked(ref)[0])["rows"]
            rows.extend(batch)
            for r in batch:
                if not r["verified"] or r.get("maximum_streak",0)>=32:
                    failures.append(dict(seed=r["seed"], offset=r["offset"], status=r["status"],
                                         independent=r["verified"], streak=r.get("maximum_streak"), file=ref))
        if failures:
            break
    verified = [r for r in rows if r["verified"]]
    timers = Counter()
    for r in verified:
        timers.update(r["timing"])
    result = dict(expected=len(entries),verified=len(verified),policy=policy,files=refs,failures=failures,
                  elapsed=perf_counter()-t,status=Counter(r["status"] for r in rows),timing=timers,
                  opportunities=sum(r.get("opportunities",0) for r in verified),deferrals=sum(len(r.get("deferrals",[])) for r in verified),
                  maximum_streak=max((r.get("maximum_streak",0) for r in rows),default=0),
                  max_actions=max((r["steps"] for r in rows),default=0))
    save(envelope,result)
    print("4A battle",kind,name,dose,len(verified),"/",len(entries),"failed",len(failures),flush=True)
    return result


def rows(item):
    return [r for ref in item["files"] for r in read(checked(ref)[0])["rows"] if r["verified"]]


def complete(item):
    return item and item["verified"]==item["expected"] and not item["failures"]


def best(stages):
    eligible = [(int(k),v["metrics"]["Hard"]) for k,v in stages.items() if complete(v)]
    eligible = [(k,v["gain"]) for k,v in eligible if v["gain"]>0 and v["counts"]["rescue"]>=v["counts"]["added"]]
    return max(eligible,key=lambda x:(x[1],-x[0]),default=(0,0.))[0]


def historical_rows(against,baseline):
    out = []
    for r in against:
        b = baseline[loop1_eval.key(r)]
        menus, cost = b["menus"], b["cost"]
        search = dict(queries=cost["queries"],deploy=0,steps=cost["transitions"],
                      candidates=menus["all_candidates"],scored=menus["shadow_queries"])
        out.append(dict(b,fight=dict(enc=b["enc"]),search=search))
    return out


def run():
    fit = read(OUT / "fit-index.json")
    doses = [int(x) for x in fit["doses"]]
    assert doses == sorted(doses) and doses
    frozen = read(NIGHT / "teachers.json")["policies"][JB]["weight"]
    teacher = read(OUT / "data-audit.json")
    all_entries, baseline = original("Hard")
    order = sorted(all_entries,key=lambda r:loop1_eval.rank("loop1-fixed-screen","Hard",*loop1_eval.entry_key(r)))
    rooms = [[r for r in order if r["job"]["room"]==room][:128] for room in ("Elite","Boss")]
    screen = [e for pair in zip(*rooms,strict=True) for e in pair]
    train = p.torch.load(checked(teacher["cache"])[0],map_location="cpu",weights_only=False)["train_sources"]
    assert not set(train).intersection(r["job"]["seed"] for r in all_entries+teacher["extra"])
    assert not {r["job"]["seed"] for r in all_entries}.intersection(r["job"]["seed"] for r in teacher["extra"])
    assert {e["job"]["enc"] for e in all_entries} == set(ENCOUNTERS)
    save(OUT / "evaluation-plan.json",dict(full=[loop1_eval.entry_key(r) for r in all_entries],
         screen=[loop1_eval.entry_key(r) for r in screen], extra=[loop1_eval.entry_key(r) for r in teacher["extra"]],
         selection="maximum positive Hard gain without net new deaths; ties use lowest dose; otherwise frozen J-B"))
    policies = {dose:read(OUT/f"dose-{dose:02}.json") for dose in doses}
    def policy(arm,dose):
        if dose==0:
            return dict(arm=JB,dose=0,base=frozen,weights={})
        return dict(arm=arm,dose=dose,base=frozen,weights=policies[dose][arm]["weights"])
    small = {arm:{} for arm in ARMS}
    full = {}
    additional = {}
    choice = {}
    direct = dict(screen={},full={},extra={})
    stop = {}
    receipt = OUT/"battle-evaluation.json"
    def snapshot():
        save(receipt,dict(screen=small,full=full,choice=choice,direct=direct,extra=additional,stopped=stop))
    with ProcessPoolExecutor(WORKERS,initializer=start) as pool:
        parity = OUT/"native-initial-parity.json"
        if not parity.is_file():
            witness = [next(e["job"] for e in all_entries if e["job"]["enc"]==name) for name in ENCOUNTERS]
            save(parity,list(pool.map(identity_probe,[(e,frozen) for e in witness])))
        for dose in doses:
            for arm in ARMS if dose in (1,4) else ARMS[::-1]:
                if arm in stop or time()+90 >= cutoff("eval"):
                    continue
                q = run_panel(pool,"screen",policy(arm,dose),screen)
                if q["failures"]:
                    stop[arm] = q["failures"]
                elif q["verified"]:
                    q["metrics"] = measure(rows(q),baseline)
                small[arm][str(dose)] = q
                snapshot()
            a,b = (small[arm].get(str(dose)) for arm in ARMS)
            if complete(a) and complete(b):
                direct["screen"][str(dose)] = measure(rows(b),{loop1_eval.key(r):r for r in rows(a)})
        for arm in ARMS:
            choice[arm] = dict(latest=doses[-1],best=best(small[arm]))
        for role in ("latest","best"):
            for arm in ARMS:
                dose = choice[arm][role]
                key = f"{arm}-{role}"
                if arm in stop or time()+90 >= cutoff("eval"):
                    continue
                if dose == 0:
                    full[key] = "frozen J-B historical verified panel"
                    continue
                q = run_panel(pool,"full",policy(arm,dose),all_entries)
                if q["failures"]:
                    stop[arm] = q["failures"]
                elif q["verified"]:
                    q["metrics"] = measure(rows(q),baseline)
                full[key] = q
                snapshot()
            a,b = (full.get(f"{arm}-{role}") for arm in ARMS)
            if isinstance(b,dict) and complete(b) and (isinstance(a,str) or complete(a)):
                target = baseline if isinstance(a,str) else {loop1_eval.key(r):r for r in rows(a)}
                direct["full"][role] = measure(rows(b),target)
            if isinstance(b,str) and isinstance(a,dict) and complete(a):
                compared = rows(a)
                result = measure(historical_rows(compared,baseline),{loop1_eval.key(r):r for r in compared})
                for section in result.values():
                    section.get("counts",{}).pop("deploy",None)
                direct["full"][role] = result
        extra = teacher["extra"]
        if extra and time()+210 < cutoff("eval") and not stop:
            x = run_panel(pool,"extra",policy(JB,0),extra)
            additional[JB] = x
            if complete(x):
                baseline_extra = {loop1_eval.key(r):r for r in rows(x)}
                for arm in ARMS:
                    dose = choice[arm]["latest"]
                    q = run_panel(pool,"extra",policy(arm,dose),extra)
                    if complete(q):
                        q["metrics"] = measure(rows(q),baseline_extra)
                    additional[arm] = q
                a,b = (additional.get(arm) for arm in ARMS)
                if complete(a) and complete(b):
                    direct["extra"]["latest"] = measure(rows(b),{loop1_eval.key(r):r for r in rows(a)})
        snapshot()


if __name__ == "__main__":
    run()
