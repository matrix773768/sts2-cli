"""Reuse a separately named dataset without a native worker, then verify cache misses fail."""
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import ExitStack
from scale_config import *
import cache
import store



def two_segments(previous,routes):
    """Publish two small genuine frames into a private registry; the first snapshot stays readable."""
    import sqlite3
    f=store.Frames(previous)
    try:
        ids=[(r["episode"],r["begin"]) for r in routes[:2]]
        payload=[f.read(*key) for key in ids]
    finally:f.close()
    with TemporaryDirectory(dir=CACHE,prefix="segment-check-") as directory, ExitStack() as stack:
        root=Path(directory)
        stack.enter_context(patch.object(store,"CACHE",root))
        stack.enter_context(patch.object(store,"INDEX",root/"index.json"))
        snapshots=[]
        for i,((episode,ordinal),raw) in enumerate(zip(ids,payload,strict=True)):
            work=root/str(i);work.mkdir()
            stage=work/"pending.sqlite"
            db=sqlite3.connect(stage)
            db.executescript(cache.SCHEMA)
            db.execute("insert into frame values(?,?,null,0,?,?)",(episode,ordinal,len(raw),raw))
            db.commit();db.close()
            ref=assets.entry(stage);save(work/"cache-build.json",dict(source=ref))
            if i==1:stage.replace(root/("segment-"+ref["sha256"]+".sqlite"))
            with patch.object(store,"RUN",work):
                store.seal()
            snapshots.append(js(work/"input-index.json"))
        assert len(snapshots[0]["segments"])==1 and len(snapshots[1]["segments"])==2
        assert snapshots[1]["segments"][0]==snapshots[0]["segments"][0]
        for i,snapshot in enumerate(snapshots):
            frames=store.Frames(snapshot)
            try:
                for j in range(i+1):assert frames.read(*ids[j])==payload[j]
                if i==0:
                    try:frames.read(*ids[1])
                    except KeyError:pass
                    else:raise AssertionError("older snapshot acquired a future frame")
            finally:frames.close()


def check():
    previous=js(RUN/"input-index.json")
    current=store.snapshot()
    assert all(r in current["segments"] for r in previous["segments"])
    master=assets.sha(store.INDEX)
    original=gz(RUN/"routes.json.gz")
    legacy=js(RUN/"selection.json")["nested"]
    indices=[legacy+i*(len(original)-legacy)//20 for i in range(20)]
    routes=original[:legacy]+[original[i] for i in indices]
    known={l["route"]:l["steps"] for l in gz(RUN/"increment-labels.json.gz")}
    with TemporaryDirectory(dir=RUN,prefix="reuse-check-") as directory, ExitStack() as stack:
        work=Path(directory)
        stack.enter_context(patch.object(cache,"RUN",work))
        stack.enter_context(patch.object(store,"RUN",work))
        stack.enter_context(patch.object(cache,"DB",work/"scratch.sqlite"))
        stack.enter_context(patch.object(cache,"workers",side_effect=AssertionError("warm cache requested a native worker")))
        zipout(work/"routes.json.gz",routes);save(work/"selection.json",dict(nested=legacy))
        cache.build()
        assert js(work/"input-index.json")==current and assets.sha(store.INDEX)==master
        for l in gz(work/"increment-labels.json.gz"):
            assert l["steps"]==known[indices[l["route"]-legacy]]
        stats=js(work/"cache-build.json")
        assert stats["counts"]["episodes_replayed"]==0 and stats["counts"].get("new_frames",0)==0
    f=store.Frames(previous)
    try:
        try:f.read("missing-test-episode",-1)
        except KeyError:pass
        else:raise AssertionError("unregistered frame accepted")
    finally:f.close()
    two_segments(previous,original)
    save(RUN/"reuse-check.json",dict(immutable_two_segment_read=True,interrupted_publish_recovered=True,additional_routes=len(indices),frames=stats["counts"]["additional_presentations"],
          native_sessions=0,replays=0,seconds=stats["seconds"],index_unchanged=True,archive_labels_equal=True))


if __name__=="__main__":check()
