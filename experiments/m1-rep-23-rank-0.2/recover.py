"""Retry technical common blocks without treating failed proofs as outcomes."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter

from run import ROOT, open_pin, output, pin, read, save
from rank02_panel import MASK, SLOTS, mix, uniform
from rank_inventory import read_gzip
from sample import sample_root, startup
from rank_native import cleanup, write_gzip


def failed(row):
    return any("technical" in option for choices in row["arms"].values() for option in choices)


def replacement(root, original, attempt, used):
    fields=("formal-reserve-v1",root["menu"]["id"],original["tier"],original["index"],attempt)
    block=uniform(1<<61,*fields,"block")
    keys=[mix((block*SLOTS+i)&MASK) for i in range(SLOTS)]
    assert not used.intersection(keys)
    used.update(keys)
    # Retain the original encounter and ordinal, including its room and fold.
    return dict(original, block=block,keys=keys,slot=uniform(SLOTS,*fields,"slot"))


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("source")
    args=cli.parse_args()
    start=perf_counter()
    source=ROOT/args.source/"result.json"
    initial=read(source)
    assert initial["phase"]=="formal" and not initial["passed"] and initial["counts"]["technical"]
    plan=read(open_pin(initial["plan"]))
    assert len(initial["records"])==len(plan["roots"])
    build=read(open_pin(initial["build"]))
    startup((open_pin(plan["binary"]),open_pin(plan["verifier"])),open_pin(build["binary"]))
    for d in ("openings","labels","proofs","runtime"):
        (output()/d).mkdir()
    counts=Counter()
    kept,attempts=[],[]
    keys={k for root in plan["roots"] for phase in ("pilot","formal") for b in root.get(phase,[]) for k in b["keys"]}
    try:
        for original in initial["records"]:
            if not original["counts"].get("technical"):
                counts.update(original["counts"])
                kept.append(original)
                continue
            root=plan["roots"][original["index"]]
            label,evidence,snapshots=(read_gzip(original["files"][x]) for x in ("labels","proofs","openings"))
            adjusted=dict(original)
            adjusted["counts"]=Counter(original["counts"])
            for pos,row in enumerate(label):
                if not failed(row):
                    continue
                block=original_block= root["formal"][pos]
                schedule=[original_block,*[replacement(root,original_block,i,keys) for i in range(3)]]
                tag=f"{root['index']:02}-{pos:02}"
                save(output()/f"repair-{tag}.json",dict(index=root["index"],position=pos,scheduled=schedule))
                for i,block in enumerate(schedule):
                    # Distinct artifact names preserve even unsuccessful retries.
                    trial=sample_root((dict(root,index=10000+original["index"]*1000+pos*4+i,repair=[block]),"repair"))
                    attempts.append(dict(root=root["index"],pos=pos,attempt=i,block=block,evidence=trial))
                    print("repair",root["index"],pos,i,trial["counts"],flush=True)
                    if not trial["counts"].get("technical"):
                        old_worlds={}
                        for a,chosen in row["chosen"].items():
                            for o,j in enumerate(chosen):
                                old_worlds[o,j]=row["arms"][a][o]
                        repaired_label=read_gzip(trial["files"]["labels"])[0]
                        label[pos]=repaired_label
                        evidence[pos]=read_gzip(trial["files"]["proofs"])[0]
                        for c, branch in enumerate(read_gzip(trial["files"]["openings"])):
                            snapshots[c]["rows"][pos]=branch["rows"][0]
                        root["formal"][pos]=block
                        before_full=sum("technical" not in world for world in old_worlds.values())
                        adjusted["counts"]["FULL"]+=trial["counts"]["FULL"]-before_full
                        adjusted["counts"]["technical"]-=len(old_worlds)-before_full
                        adjusted["counts"]["shared"]+=trial["counts"]["shared"]-(8-len(old_worlds))
                        adjusted["open_cpu_s"]+=trial["open_cpu_s"]
                        adjusted["matching_cpu_s"]+=trial["matching_cpu_s"]
                        adjusted["open_wall_s"]+=trial["open_wall_s"]
                        adjusted["recover_s"]+=trial["recover_s"]
                        adjusted["recoveries"]+=trial["recoveries"]
                        adjusted["openings"]+=trial["openings"]
                        break
                else:
                    raise RuntimeError(f"All equivalent condition replacements failed for {tag}")
            for name,payload in zip(("labels","proofs","openings"),(label,evidence,snapshots),strict=True):
                path=output()/name/f"{original['index']:02}.json.gz"
                write_gzip(path,payload)
                adjusted["files"][name]=pin(path)
            counts.update(adjusted["counts"])
            kept.append(adjusted)
    finally:
        cleanup()
    revised=output()/"plan.json"
    save(revised,dict(plan,repaired_from=initial["plan"]))
    save(output()/"result.json",dict(initial,repaired_from=pin(source),replacements=attempts,
         plan=pin(revised),records=kept,counts=counts,passed=not counts["technical"],
         recovery_wall_s=perf_counter()-start))


if __name__=="__main__":
    main()
