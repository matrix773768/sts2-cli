"""Compare compact against the frozen original at conditional Hard entrances."""
from collections import Counter

from battle import HIST, force_replay
from hard_paths import OUT, RAW, ROOMS, pinned, read, save, sha


def run():
    from pipeline import Lane, Native, p
    import pipeline
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    selected=OUT/"panel.json"
    panel=read(selected)["panels"]
    entries=[row for r in ROOMS for row in panel[r][:8]]
    proof=pinned(read(HIST/"protocol.json")["assets"]["greedy"])
    summary={}
    for arm in ("A32","O64","O96"):
        ref=Lane(arm,"original")
        optimized=Lane(arm,"compact")
        warm=Native(optimized.exe,True)
        verified=Counter()
        try:
            for item in entries:
                job=dict(item["job"],open=True,search=True,transition_limit=int(arm[1:]))
                cold=Native(ref.exe,False)
                try:
                    ref.clock=Counter()
                    a,am,aq=cold.run(job,ref.score,ref.outer,ref.clock,capture=True)
                finally:
                    cold.close()
                optimized.clock=Counter()
                b,bm,bq=warm.run(job,optimized.score,optimized.outer,optimized.clock,capture=True)
                assert am==bm and aq==bq
                assert (a["hash"],a["settled"],a["tape"])==(b["hash"],b["settled"],b["tape"])
                def search(w):
                    return [{k:v for k,v in m.items() if k not in ("generation_ns","inference_ns")} for m in w["search_log"]]
                assert search(a)==search(b)
                audited,=force_replay(p,proof,[item["job"]],[b])
                assert audited["settled"]==b["settled"]
                verified.update(fights=1,scored=len(am),logits=optimized.clock["open_logits_checked"],
                                compact_boundaries=optimized.clock["compact_board_checks"])
        finally:
            warm.close()
        summary[arm]=dict(verified)
    save(OUT/"hard-conditional-parity.json",dict(panel=sha(selected),counts=summary))
    print(summary,flush=True)


if __name__=="__main__":
    run()
