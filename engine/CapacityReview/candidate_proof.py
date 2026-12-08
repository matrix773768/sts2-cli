"""Independently force every exact archived complete candidate to its C boundary."""
from concurrent.futures import ThreadPoolExecutor

from review_paths import OUT,RAW,read,receipt,save,verify_asset
from classic import configure,entries,root_job
from native_eval import frozen_assets
from pipeline import digest,p


def verify_scene(case,scene):
    q=root_job(case,scene)
    options=scene["search"]["options"]
    tapes={tuple(x["path"]):x["steps"] for x in scene["traces"] if not x["blocked"]}
    engine=verify_asset(frozen_assets()["independent"])
    records=[]
    for start in range(0,len(options),8):
        block=options[start:start+8]
        batch=[dict(q["job"],force=o["actions"],witness=True,search=False,open=True,detail=False) for o in block]
        for i,(opt,w) in enumerate(zip(block,p.sim(batch,engine),strict=True),start):
            path=opt["actions"]
            rows=w["rows"][:len(path)]
            observed=[dict(board=r["board"],menu=r["full_menu"],action=r["action"],native=r["native"]) for r in rows]
            assert [r["native"] for r in rows]==path and observed==tapes[tuple(path)],(q["id"],i)
            f=w["settled"][0] if w["settled"] else None
            if opt["end"].get("terminal"):
                assert f and len(f["actions"])==len(path) and f["hp"]==opt["end"]["hp"],(q["id"],i)
            else:
                reached=(f["cs"] if f else w.get("unsettled_cs",[]))
                assert [len(path)-1,opt["end"]] in reached,(q["id"],i)
            records.append(dict(option=i,terminal=bool(opt["end"].get("terminal")),path=path,
                                prefix=digest(observed),endpoint=digest(opt["end"]),native_hash=w["hash"]))
    path=RAW/"candidate-proofs"/f'{q["id"]}.json.gz'
    save(path,dict(id=q["id"],proofs=records,scope="force each complete path using independent historical native collector"))
    return dict(id=q["id"],proofs=len(records),raw=receipt(path))


if __name__=="__main__":
    configure()
    jobs=[(case,scene) for case in entries() for scene in case["scenes"]]
    with ThreadPoolExecutor(6) as pool:
        results=list(pool.map(lambda q:verify_scene(*q),jobs))
    save(OUT/"candidate-proof.json",dict(results=results,total=sum(r["proofs"] for r in results)))
    print("Independently restored each archived candidate",sum(r["proofs"] for r in results),flush=True)
