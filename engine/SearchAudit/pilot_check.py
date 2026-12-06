"""Independently replay the separate pilot invariance witnesses."""
from collections import Counter
from time import perf_counter

from estimate import verify
from runtime_audit import Runtimes
from search_study import OUT, open_pin, read, save, sha


def run():
    start=perf_counter()
    roots={r["id"]:r for r in read(OUT/"reference-design.json")["pilot"]}
    final=read(OUT/"pilot.json")
    published=[]
    failures=Counter()
    data, jobs = [], []
    for ref in final["files"]:
        item=read(open_pin(ref))
        if "results" not in item or not item["fairness"]:
            failures["missing witness"]+=1
            continue
        key=item["id"]
        f=item["fairness"]
        x=f["witness"]
        if "fight" not in x:
            failures[x["status"]]+=1
            continue
        job=roots[key]["job"]
        jobs.append(dict(job,open=True,search=False,force=[],paired_sample=x["sample"],
                         paired_audit=[r[1] for r in x["fight"]["actions"]]))
        data.append(x)
        published.append(dict(id=key,ref=ref,probe=f["route"],sample=x["sample"],scramble=f["perturb"],
                              final_witness_identical=f["shadow"],first_research_step=x["first_research_step"]))
    with_run=Runtimes()
    try:
        proof_wall=verify(with_run,data,jobs)
    finally:
        with_run.close()
    for row,r in zip(published,data,strict=True):
        row.update(proof=r["proof"],verified=r["verified"])
        assert r["verified"],row
    save(OUT/"pilot-invariance-proofs.json",dict(native=with_run.identity["independent_conditional"],
        pilot=sha(OUT/"pilot.json"),witnesses=published,unavailable=failures,
        wall=perf_counter()-start,independent_wall=proof_wall))
    assert len(published)>=24
    print("independent fairness witnesses",len(published),"unavailable",failures,flush=True)


if __name__=="__main__":
    run()
