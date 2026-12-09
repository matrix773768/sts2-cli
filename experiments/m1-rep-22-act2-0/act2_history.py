"""Audit frozen summary ledgers with separate denominators and provenance."""
from collections import Counter

from act2_entry import REPO, read, save, sha


def run(output):
    files={}
    def ledger(rel):
        path=REPO/"experiments"/rel
        files[rel]=sha(path)
        return read(path)

    route="m1-rep-18-chance-2.2/"
    panels={}
    for file in ("act-results.json","direct-results.json","direct-nb-results.json"):
        batch=ledger(route+file)
        panels[file]=dict(worlds=batch["assigned"],arms={
            arm:{k:a[k] for k in ("attempted","verified","status","invalid","b_samples","c_labels","sample_failures")}
            for arm,a in batch["arms"].items()})
    fallback=ledger("m1-rep-18-chance-2.1/fallback-engineering.json")
    ch_cache=ledger(route+"cached-proof-acceptance.json")
    outer0={}
    for mode in ("formal","extra"):
        panel=ledger(f"m1-rep-20-outer-0/build-analysis-{mode}.json")
        outer0[mode]={k:panel[k] for k in ("total","conditional","native_invalid")}
    outer0["directed_rejections"]=ledger("m1-rep-20-outer-0/native-negatives.json")
    outer1=ledger("m1-rep-20-outer-1/dataset.json")
    outer2={}
    for role in ("train","dev","confirm"):
        panel=ledger(f"m1-rep-20-outer-2/production-{role}.json")
        outer2[role]=dict(assigned=panel["assigned"],produced=panel["produced"],stats=panel["stats"])
    missing_boss=ledger("m1-rep-20-outer-2/boss-progress-missing-witnesses.json")
    outer2["masked_boss_progress_cases"]=len(missing_boss["cases"])
    build=ledger("m1-rep-20-outer-3/production-progress.json")
    build_confirm=ledger("m1-rep-20-outer-3/battle-confirm.json")
    imports=ledger("m1-rep-20-outer-3/training-world-progress.json")
    panel_roles=Counter()
    for row in build["batches"]:
        panel_roles[row["role"]]+=row["attempted"]
    outer4=ledger("m1-rep-20-outer-4/play-confirm.json")
    perf=ledger("m1-rep-21-perf-1/summary.json")
    save(output/"result.json",dict(sources=files,chance22=panels,
        chance21_online_rejection={k:fallback[k] for k in ("seed","verified","fallback_roots","fields")},
        chance22_cache_acceptance={k:v for k,v in ch_cache.items() if k not in ("rows","file","binary")},
        outer0=outer0,outer1={k:outer1[k] for k in ("source_role","joined","missing","labels")},
        outer2=outer2,outer3=dict(production_counts=build["counts"],attempts_by_role=panel_roles,
                       confirm_counts=build_confirm["counts"],natural_source_imports=imports["counts"]),
        outer4={k:outer4[k] for k in ("assigned","processed","counts","systemic_native_error")},
        perf1_build={k:{f:perf[k]["result"][f] for f in ("verified","exact","proof_native")}
                     for k in ("build-old-metered","build-cache-metered")},
        caveats=["Counts represent each frozen cohort. Overlapping sources, query families and baseline repetitions are not addable.",
                 "Published admission totals do not identify every rejected attempt or distinguish all online catches from post-run catches.",
                 "The same Rust rules backend is shared by production and replay." ]))
