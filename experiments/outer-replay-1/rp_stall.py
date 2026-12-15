"""Independently decode the unfinished combat, without raising its action ceiling."""
from cradle import *
from rp_run import *
from rp_compile import modify,compile_native


def study(tag):
    check()
    verify_backend()
    root=JOB/"stall"/tag
    src=JOB/"seek/learn/L/1814451841/0062.json.gz"
    d=read(src)
    w=d["world"]
    assert d["verified"] and d["status"]=="Truncated" and len(w["tape"])==2500
    f=w["ov_fights"][-1]
    assert f["enc"]=="CONSTRUCT_MENAGERIE_NORMAL"
    tree=root/"source"
    shutil.copytree(JOB/"observer/f1/source",tree)
    code=modify(tree/"src/bin/act2_evidence.rs",[
        ("if stage >= 3 {",'if enc == "CONSTRUCT_MENAGERIE_NORMAL" && index>=604 {')])
    binary=compile_native(tree/"Cargo.toml","rep_tp8_pool",2,JOB/"target-live")
    out=root/binary.name
    shutil.copyfile(binary,out)
    process=BoundaryReplay(out,True)
    try:
        v,=process.check([dict(seed=d["seed"],act2_replay=w["tape"])])
        assert not v["death"] and not v["victory"] and v["end"]==w["ov_end"]
        frames=v["actions"]
        assert len(frames)==len(w["tape"])-f["step"]
        assert [a["id"] for a in frames]==w["tape"][f["step"]:]
        ref=put(root/"actions.json.gz",frames)
        def progress(a):
            return [a["hero"],[[e["kind"],e["hp"]] for e in a["enemies"]]]
        current=progress(frames[-1])
        last=max([i for i,r in enumerate(frames) if progress(r)!=current] or [-1])
        after=frames[last+1]
        print(put(root/"summary.json",dict(source=pin(src),binary=pin(out),file=code,frames=ref,
            enemy=f["enc"],start=f["step"],n=len(frames),opening=progress(frames[0]),end=current,
            plateau=after["step"],last_round=frames[-1]["round"],start_round=after["round"],
            tail_actions=dict(Counter((a["card"] or {}).get("kind",a["action"].split(" ")[0]) for a in frames[last+1:])))))
    finally:
        process.close()


if __name__=="__main__":
    study(sys.argv[1])
