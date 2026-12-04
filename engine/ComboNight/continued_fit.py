"""Optional REP-12B.2 fixed-data continuation, preserving the exact 4,096-step optimizer state."""
from identity import *
import shutil

CONTRACT=dict(generation="g1",data_fights=65536,from_step=4096,to_step=8192,
    trigger="Unclear learned ability, and the selected full value family improves mean development RMSE by at least 1% from its first four to last four observations. Proceed only with measured slack beyond 4,096 common final worlds, single-battle confirmation and archive.",
    choice="Continue the preselected value family, with the same continuation mix, optimizer and sampler. Use the pre-registered natural and candidate-ranking criterion, then require higher paired mean HP and win upper bound >= -0.01 against the previously selected search configuration on the same 256 development worlds.",
    first_panel="Initial 4,096-step challenger, factorial and previously defined second-generation decision are retained independently.")

def register():
    path=OUT/"fixed-data-extension-contract.json"
    if path.exists():assert read(path)["contract"]==CONTRACT
    else:
        assert not (OUT/"g1-initial-value-selection.json").exists() and not (OUT/"final-seal.json").exists()
        write(path,dict(contract=CONTRACT,registered=time.time(),current_full_steps=read(OUT/"v1-main-curve.json")["rows"][-1]["step"]))

def resume(family):
    assert family in ("v1-main","v1-aux")
    import fit_value
    tag="v1-extended"
    for suffix in ("-last.pt","-best.pt"):
        dest=MODEL/(tag+suffix)
        if not dest.exists():
            temp=dest.with_suffix(".seed");shutil.copyfile(MODEL/(family+suffix),temp);sharing_retry(os.replace,temp,dest)
    frozen=read(OUT/(family+"-inputs.json.gz"));write(OUT/(tag+"-inputs.json.gz"),frozen)
    assert frozen["sorted_prefix_fights"]==CONTRACT["data_fights"]
    state=fit_value.torch.load(MODEL/(tag+"-last.pt"),map_location="cpu",weights_only=False)
    assert CONTRACT["from_step"]<=state["step"]<=CONTRACT["to_step"] and state["continuation"]=="g1"
    fit_value.main(tag,"g1",CONTRACT["data_fights"],CONTRACT["to_step"],family=="v1-aux",state["parent"])

if __name__=="__main__":
    if sys.argv[1]=="register":register()
    else:resume(sys.argv[1])
