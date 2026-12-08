"""Materialize a small public feature/target catalogue from verified raw labels."""
from collections import Counter, defaultdict

from paths20 import OUT, read, save, sha
from sources20 import order

PUBLIC_BUILD=("deck","relics","potions","potion_slots","belt","max","gold")
PUBLIC_CONTEXT=("act","floor","region","boss","ascension","monster_visits","elite_visits")
BATTLE_POLICY="B2-NBC"


def emit():
    builds=[]
    targets=[]
    omitted=Counter()
    manifests={}
    partition={}
    for panel in ("formal","extra"):
        plan=OUT/f"build-plan-{panel}.json.gz"
        evidence=OUT/f"build-results-{panel}.json.gz"
        if not plan.exists() or not evidence.exists():
            continue
        manifests[panel]=dict(plan=sha(plan),results=sha(evidence))
        for item in read(plan)["builds"]:
            state=item["record"]["source"]
            features={k:state[k] for k in PUBLIC_BUILD}
            context={k:state[k] for k in PUBLIC_CONTEXT}
            identity=f'{panel}:{item["id"]}'
            member=dict(id=identity,features=features,context=context,
                        build_fingerprint=order("public-build20",features).hex(),
                        source_world=item["seed"],source_group=item["group"],
                        deployment_origin=item["kind"],stage=item["stage"],source=item["source"])
            builds.append(member)
            earlier=partition.setdefault(item["seed"],panel)
            assert earlier==panel, "cross-panel source world overlap"
        allocation=read(evidence)
        for label in allocation["rows"]:
            if label["arm"]!=BATTLE_POLICY:
                omitted["different_policy"]+=1
                continue
            if not label["verified"]:
                omitted[label["status"]]+=1
                continue
            ident=f'{panel}:{label["build"]}'
            targets.append(dict(build=ident,query_type="public_boss" if label["class_"]=="boss" else "hypothetical_pool_member",
                query_class=label["class_"],entry_mode=label["hp_kind"],hp_in=label["start"],
                initial_board_hp=label["before_board_hp"],hp_end=label["hp"],survived=label["win"],
                loss_given_win=label["start_max"]-label["hp"] if label["win"] else None,
                potions_spent=label["pots"],max_hp_end=label["after_max"],deck_changed=label["changed_deck"],
                replicate=label["replicate"],fold=label["fold"],physical_key=label["key"],
                receipt=label["file"]))
        omitted["unstarted"]+=allocation["assigned"]-len(allocation["rows"])
    catalogue={f'{p}:{b["id"]}':b["encounters"] for p in manifests
               for b in read(OUT/f"build-plan-{p}.json.gz")["builds"]}
    for label in targets:
        label["encounter"]=catalogue[label["build"]][label["query_class"]]
    count=Counter(t["entry_mode"] for t in targets)
    by_group=defaultdict(set)
    for b in builds:
        by_group[b["source_world"]].add(b["id"])
    assert len({(t["build"],t["encounter"],t["entry_mode"],t["replicate"]) for t in targets})==len(targets)
    save(OUT/"data-catalogue.json.gz",dict(schema="sts2.public-build-value.0", policy=BATTLE_POLICY,
         damage_loss="source max HP minus verified terminal HP given victory", death_y=0,
         admitted_status="verified native terminal", scope="opened Act I pilot inventory",
         holdout_rule="world and counterfactual siblings grouped; draw new worlds for independent confirmation",
         permitted_features=dict(build=PUBLIC_BUILD,context=PUBLIC_CONTEXT,
                  query=("encounter","query_type","query_class","entry_mode","hp_in")),
         manifests=manifests,excluded=dict(omitted),counts=dict(count),
         worlds=len(by_group),builds=builds,labels=targets))
    print("public catalogue",len(builds),"builds",len(by_group),"worlds",dict(count),"excluded",dict(omitted))


if __name__=="__main__":
    emit()
