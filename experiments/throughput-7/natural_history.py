"""Check plan execution on the six archived THROUGHPUT-4 FULL natural runs."""
from argparse import ArgumentParser
from collections import Counter

from plan_audit import ASSET, BASE, HERE, ROOT, check, load, pin, plan_rows, save, sha, summarize


def run(out):
    archive = HERE.with_name("throughput-4")/"archive.json"
    index = archive.with_name("external-index.json.gz")
    assert sha(index)==load(archive)["index_sha256"]
    refs = {r["path"]:r for r in load(index)}
    natural = ASSET/"experiment-logs/throughput-4/natural-v1/result.json"
    ref = refs[natural.relative_to(ASSET).as_posix()]
    certified = load(check(ref))
    assert certified["verified"]==len(certified["cases"])==6
    records, runs = [], []
    for run in certified["cases"]:
        source = run["candidate"]
        assert source == refs[source["path"]]
        item = load(check(source))
        world, route, proof = (item[key] for key in ("world","result","proof"))
        assert item["verified"] and item["verification"]=="FULL" and proof["actual"] and proof["outside"] and not route["invalid"]
        assert item["seed"]==run["seed"]==world["world"] and route["tape"]==world["tape"]
        counts = proof["counts"]
        for label in ("b","c"):
            assert counts[f"{label}_submitted"]==counts[f"{label}_passed"]
            assert counts[f"{label}_quotes"]==len(route[label+"_receipts"])
        marked = world["act2_milestones"].get("act2_open")
        act2 = marked["step"] if marked else len(world["tape"])
        seen = []
        for fight in world["settled"]:
            start = fight["entry_step"]
            actions = len(fight["actions"])
            query = [q for q in world["search_log"] if start<=q["step"]<start+actions]
            seen.extend(q["step"] for q in query)
            conditions = {cl:[q for q in route[cl.lower()+"_receipts"] if start<=q["step"]<start+actions] for cl in ("B","C")}
            rows = plan_rows(dict(actions=world["tape"][start:start+actions],fight=fight,queries=query,hp=fight["hp"],
                             actual_proof={"cs":fight["cs"]},conditional_B=conditions["B"],conditional_C=conditions["C"]))
            tier = {"Weak":"N","Normal":"N","Ordinary":"N","Elite":"E","Boss":"Boss"}[fight["room"]]
            records.append(dict(seed=item["seed"],act=1 if start<act2 else 2,tier=tier,floor=fight["floor"],
                          entry_hp=fight["entry"],max_hp=fight["before"][0],actions=actions,
                          pre_draw_markers=len(fight["cs"]), collector_cpu_ns=None,
                          short=sum(s["verified"] for qs in conditions.values() for q in qs for s in q["samples"]),
                          evidence=source,roots=rows))
        assert seen==[q["step"] for q in world["search_log"]]
        runs.append(dict(seed=item["seed"],group=run["group"],status=world["status"],source=source))
    # Derive chargeable O96 opportunities only from previously selected paths.
    bands = {f"{act}/{tier}":summarize([r for r in records if r["act"]==act and r["tier"]==tier])
             for act in (1,2) for tier in ("N","E","Boss")}
    out.mkdir(exist_ok=False,parents=True)
    save(out/"battles.json.gz",records)
    save(out/"result.json",dict(base=BASE,historical=ref,archive_sha256=sha(archive),runs=runs,
         hp_below_max=sum(r["entry_hp"]<r["max_hp"] for r in records),lowest_entry_hp=min(r["entry_hp"] for r in records),
         room_counts=dict(Counter(f'{r["act"]}/{r["tier"]}' for r in records)),bands=bands,summary=summarize(records),
         details=pin(out/"battles.json.gz")))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--job",default="natural-history")
    args = cli.parse_args()
    assert args.job.isascii() and args.job.replace("-","").isalnum()
    run(ROOT/args.job)
