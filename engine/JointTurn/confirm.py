"""Formal worlds are opened solely after sealing the model, arms, limits and seed count."""
from measure import *
def main():
    seal=read(OUT/"formal-seal.json")
    amendment_path=OUT/"verification-amendment.json"
    amendment=read(amendment_path) if amendment_path.exists() else None
    hashes=seal["hashes"].copy()
    if amendment:
        assert amendment["seal"]==sha(OUT/"formal-seal.json")
        assert amendment["before"]==hashes["rollouts.py"]
        hashes["rollouts.py"]=amendment["after"]
    assert all(sha(HERE/name)==h for name,h in hashes.items())
    assert all(sha(OUT/name)==h for name,h in seal["seal_inputs"].items())
    assert all(sha(ASSET/p["path"])==p["sha256"] for p in [seal["main_exe"],seal["checkpoint"],*([seal["probe"]] if seal["probe"] else [])])
    cfg=seal["limit_config"]
    for stage,split,field,kind in [("independent-battle","formal_battle","battle","battle"),("independent-act","formal_run","whole","run")]:
        if (OUT/(stage+".json")).exists():continue
        arms=seal[f"formal_{field}_arms"];n=seal[f"formal_{field}_worlds"]
        storage_stage=stage+"-capped-replay" if kind=="run" and amendment else stage
        result,clock=run_panel(storage_stage,arms,split,n,cfg,kind)
        assert result["worlds"]==n and result["min_seed"]==SPLITS[split][0] and result["all_replayed"]
        if stage!=storage_stage:write(OUT/(stage+".json"),result)
        write(OUT/(stage+"-compute.json"),clock)
if __name__=="__main__":main()
