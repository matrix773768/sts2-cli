"""Count observed victory deferrals and check a source-bound terminal HP ceiling."""
from collections import Counter
from statistics import fmean
from time import perf_counter
import numpy as np

from portfolio_paths import ASSET, EXP, OUT, RAW, checked, digest, pin, read, save
from pipeline import digest as native_digest

LARGE=EXP/"m1-rep-14-loop-2-large"
OLD_NAME="O96"
BASE_NAME="J-B-2048-O96"
CARDS={"StrikeIronclad","DefendIronclad","PerfectedStrike","Bash","AscendersBane","SporeMind","Slimed"}
RELICS={"BurningBlood","PreciseScissors"}


def summarize(records):
    menu_count=choices=opportunities=delays=0
    fight_opportunities=fight_delays=max_streak=0
    actual=[]
    failures=Counter()
    lengths=[]
    summaries=[]
    for row in records:
        menu_count+=len(row["menus"])
        status=row["status"]
        if not row["verified"]:
            failures[status]+=1
        length=row.get("steps",len(row.get("actions",[])))
        lengths.append(length)
        fight_opp=streak=longest=0
        events=[]
        for q in row["menus"]:
            j=q.get("chosen")
            if j is None:
                streak=0
                continue
            options=q["options"]
            values=q.get("scores")
            if values is None or len(values)!=len(options):
                streak=0
                continue
            chosen=options[j]
            path=chosen["actions"]
            if row["verified"]:
                assert row["actions"][q["step"]:q["step"]+len(path)]==path
            choices+=1
            win=[o["end"]["hp"] for o in options if o["end"].get("terminal") and o["end"]["hp"]>0]
            if not win:
                streak=0
                continue
            opportunities+=1
            fight_opp+=1
            c=chosen["end"]
            if c.get("terminal"):
                streak=0
                continue
            streak+=1
            longest=max(longest,streak)
            h=max(win)
            keys=("hp","max_hp","relics","potions","powers","enemies","phase","hand","discard","exhaust","bag","top","bottom","play")
            change=row["hp"]-h if row["verified"] else None
            events.append(dict(step=q["step"],turn=q["turn"],selected_prediction=values[j],available_win=h,
                               predicted_gap=values[j]-h,realized_gap=change,
                               endpoint_fingerprint=digest(c),public_endpoint={k:c[k] for k in keys if k in c}))
            if change is not None:
                actual.append(change)
        if fight_opp:
            fight_opportunities+=1
        if events:
            fight_delays+=1
            delays+=len(events)
            max_streak=max(max_streak,longest)
        summaries.append(dict(seed=row["seed"],offset=row["offset"],status=status,actions=length,
                              menus=len(row["menus"]),opportunities=fight_opp,events=events,
                              longest=longest,settled_hp=row.get("hp") if row["verified"] else None))
    pred=[e["predicted_gap"] for x in summaries for e in x["events"]]
    result=dict(fights=len(records),menu_count=menu_count,scored_actual_choices=choices,
                opportunity_menus=opportunities,delays=delays,fight_opportunities=fight_opportunities,
                fight_delays=fight_delays,max_consecutive_choices=max_streak,
                failure_status=failures,battle_length_q50_q95_max=np.quantile(lengths,[.5,.95,1]).tolist() if lengths else [],
                predicted_gap_q05_q50_q95=np.quantile(pred,[.05,.5,.95]).tolist() if pred else [],
                realized_continuation_count=len(actual),realized_gain_mean=fmean(actual) if actual else None,
                realized_gain_count=[sum(x>0 for x in actual),sum(x==0 for x in actual),sum(x<0 for x in actual)],
                settled_delay_by_fight=Counter(
                    "ever_exceeds_immediate" if any(x["realized_gap"]>0 for x in f["events"]) else
                    "all_equal" if all(x["realized_gap"]==0 for x in f["events"]) else "never_exceeds_immediate"
                    for f in summaries if f["events"] and f["settled_hp"] is not None))
    return result,summaries


def historic():
    result={}
    for folder in sorted((EXP/"m1-rep-12j-hard-learn/review").glob("case-*")):
        z=read(folder/"witness.json.gz")
        q=z["entry"]["job"]
        for arm,data in z["full"].items():
            run=data["run"]
            proof=data["verified"]
            assert proof["verified"]
            fight,=run["settled"]
            menus=[]
            for row in run["search_log"]:
                v=row.get("scoring",{}).get("values",{}).get(arm)
                menus.append(dict(row,scores=v))
            result.setdefault(arm,[]).append(dict(seed=q["seed"],offset=len(q["prefix"]),status=run["status"],
                               verified=True,hp=fight["hp"],actions=[a[1] for a in fight["actions"]],
                               menus=menus))
    return result


def source_witness():
    z=read(LARGE/"failure-witness.json")["cases"][0]
    loc,_=checked(z["record"])
    raw=read(loc)
    run=raw["result"]
    dev=read(LARGE/"failure-diagnostic.json")
    assert any(q.get("record")==z["record"] for q in dev["probes"])
    proof=read(LARGE/"failure-control.json")
    assert proof["probes"][0]["status"]=="BattleVictory"
    row=dict(seed=z["world"],offset=raw["entry"]["offset"],status=run["status"],verified=False,
             menus=run["search_log"],steps=run["steps"])
    summary,events=summarize([row])
    proven=[]
    for event in events[0]["events"]:
        c=event["public_endpoint"]
        players={tag["kind"] for zone in ("hand","discard","exhaust","top","bottom","play") for tag in c[zone]}
        players.update(tag["kind"] for tag,_ in c["bag"])
        villains=[e for e in c["enemies"] if e["hp"]>0]
        assert players<=CARDS
        assert {r[0] for r in c["relics"]}==RELICS and not c["potions"] and not c["powers"]
        assert len(villains)==1 and villains[0]["kind"]=='MonsterId("TwigSlimeS")' and not villains[0]["powers"]
        assert villains[0]["visible_intents"]==["Attack"] and c["phase"]=="PlayerTurnStart"
        upper=min(c["max_hp"],c["hp"]+6)
        proven.append(dict(step=event["step"],public_hp=c["hp"],max_hp=c["max_hp"],
                           upper_HP=upper,available=event["available_win"],predicted=event["selected_prediction"],
                           excess=event["selected_prediction"]-upper))
    assert len(proven)==z["continuation_over_available_win"]
    source=ASSET/"engine-builds/rep12a1-v1/simulation/crates"
    files=[source/path for path in (
        "sts2-core/src/relic_effects/burning_blood.rs",
        "sts2-core/src/combat_loop.rs",
        "sts2-core/src/run_manager.rs",
        "sts2-content/src/relics/shop_event.rs",
        "sts2-content/src/monsters/act1_weak.rs",
        "sts2-content/src/cards/curse/curse_marker.rs",
        "sts2-content/src/cards/ironclad/bash.rs",
        "sts2-content/src/cards/ironclad/perfected_strike.rs",
        "sts2-content/src/cards/ironclad/defend_ironclad.rs",
        "sts2-content/src/cards/ironclad/strike_ironclad.rs",
        "sts2-content/src/cards/status_specs_generated.rs")]
    binding=ASSET/"engine-builds/rep13-search-1/source/Cargo.toml"
    assert "rep12a1-v1/simulation/crates/sts2-core" in binding.read_text(encoding="utf8")
    bounds=dict(proven=proven,observed_exceeds=sum(q["excess"]>0 for q in proven),
                max_excess=max(q["excess"] for q in proven),
                source_pins=[pin(p) for p in [*files,binding]],reference_win_available_at_menu=45,upper=45,
                rationale="exact for these public C states: no reachable mid-combat healing or generation; sole +6 on victory",
                record=z["record"],control=proof["probes"][0])
    return summary,events,bounds


def compare_probe(pack,rows,arm,entries):
    if arm not in pack["policies"]:
        return dict(checked=0,conflicts=[])
    policy=pack["policies"][arm]
    exact=0
    errors=[]
    for row in rows:
        if not row["verified"]:
            continue
        e=entries[row["seed"],row["offset"]]
        q=e["job"]
        pid=f'{q["seed"]}:{digest(q["prefix"])}'
        base="Hard" if q["room"] in ("Elite","Boss") else "Natural"
        old=policy["performance"].get(base,{}).get(pid)
        if not old:
            continue
        exact+=1
        if (old.get("hp"),old.get("tape"))!=(row["hp"],native_digest(row["actions"])):
            errors.append(dict(id=pid,current=row["hp"],archived=old.get("hp")))
    return dict(checked=exact,conflicts=errors)


def run():
    started=perf_counter()
    result={}
    details={}
    historic_summary={}
    for key,rows in historic().items():
        historic_summary[key],details["archived:"+key]=summarize(rows)
    manifest=read(OUT/"terminal-probe.json")
    plan=read(OUT/"terminal-probe-plan.json")
    entries={(e["job"]["seed"],len(e["job"]["prefix"])):e for e in plan["entries"]}
    root=read(OUT/"catalog.json")
    path,_=checked(root["matrix"])
    pack=read(path)
    parity={}
    for arm,refs in manifest["files"].items():
        rows=[]
        for ref in refs:
            path,_=checked(ref)
            record=read(path)
            rows.append(dict(record,menus=record.get("menus",record.get("raw",{}).get("search_log",[]))))
        result[arm],details[arm]=summarize(rows)
        parity[arm]=compare_probe(pack,rows,arm,entries)
    bad,details["G3-O32-witness"],bound=source_witness()
    asset=RAW/"terminal-events.json.gz"
    save(asset,details)
    save(OUT/"terminal-analysis.json",dict(historical_targeted=historic_summary,probe=result,probe_parity=parity,
         failure=bad,bound=bound,events=pin(asset),elapsed=perf_counter()-started))
    print("terminal",[(a,p["fights"],p["opportunity_menus"],p["delays"]) for a,p in result.items()],
          "defect",bound["observed_exceeds"],"parity",parity,flush=True)


if __name__=="__main__":
    run()
