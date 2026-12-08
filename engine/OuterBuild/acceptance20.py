"""Check label assignments and same-HP native entrance equivalence."""
from collections import Counter, defaultdict

from paths20 import OUT, open_pin, read, save, sha

ARM="B2-NBC"


def raw(row):
    return read(open_pin(row["file"]))


def run():
    panels={}
    resampled=[]
    for panel in ("pilot","formal","extra"):
        plan=OUT/f"build-plan-{panel}.json.gz"
        results=OUT/f"build-results-{panel}.json.gz"
        design=read(plan)
        packet=read(results)
        assert sha(plan)==packet["plan"]
        builds={b["id"]:b for b in design["builds"]}
        assert len(builds)==len(design["builds"])
        def ident(r):
            return tuple(r[k] for k in ("build","class_","replicate","arm"))+(r.get("hp_kind",r.get("query",{}).get("hp")),)
        allocated={ident(r):r for r in design["cases"]}
        observed={ident(r):r for r in packet["rows"]}
        assert len(allocated)==len(design["cases"])==packet["assigned"]
        assert len(observed)==len(packet["rows"])
        assert set(observed)<=set(allocated)
        full={}
        for k,r in observed.items():
            a=allocated[k]
            assert a["seed"]==r["seed"] and a["query"]["key"]==r["key"]
            assert a["query"]["enc"]==builds[r["build"]]["encounters"][r["class_"]]
            if not r["verified"]:
                assert "hp" not in r and "win" not in r
            elif r["hp_kind"]=="full" and r["arm"]==ARM:
                full[(r["build"],r["class_"],r["replicate"])]=r
        parity=Counter()
        for r in observed.values():
            if not r["verified"]:
                continue
            k=(r["build"],r["class_"],r["replicate"])
            match=full.get(k)
            if not match:
                continue
            is_hp_control=r["arm"]==ARM and r["hp_kind"]=="actual" and r["start"]==r["start_max"]
            is_hard_control=r["arm"]=="B2-NB" and r["hp_kind"]=="full" and r["class_"] in ("boss","elite")
            if is_hp_control or is_hard_control:
                reason="hard_same_policy" if is_hard_control else "natural_HP_already_full"
                assert all(r[f]==match[f] for f in ("start","start_max","before_board_hp","win","hp","pots","steps")),(panel,k,reason)
                a,b=raw(r),raw(match)
                assert a["entry"]==b["entry"] and a["actions"]==b["actions"] and a["after"]==b["after"],(panel,k,reason)
                parity[reason]+=1
        by_group=defaultdict(set)
        for r in full.values():
            by_group[(r["build"],r["class_"])].add(r["key"])
        samples={}
        for build,cls in sorted(by_group):
            rs=by_group[build,cls]
            if len(rs)>=8 and cls not in samples:
                witnesses=[r for (i,room,_),r in full.items() if i==build and room==cls]
                varying=len({str(raw(r)["entry"]["initial"]["board"]) for r in witnesses})
                samples[cls]=dict(build=build,key_count=len(rs),distinct_initial_boards=varying)
        a=dict(locked=packet["assigned"],observed=len(packet["rows"]),parity=dict(parity),board_key_checks=samples)
        panels[panel]=a
        resampled.extend(rs for rs in by_group.values() if len(rs)>=8)
    assert all(a["board_key_checks"] for k,a in panels.items() if k!="pilot")
    save(OUT/"label-acceptance.json",dict(panels=panels,distinct_key_sets=len({tuple(sorted(k)) for k in resampled})))
    print("label acceptance",panels)


if __name__=="__main__":
    run()
