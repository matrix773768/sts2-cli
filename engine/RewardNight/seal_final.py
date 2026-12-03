"""Verify the last committed restart and the preselected Best before exposing new worlds."""
from night_inputs import *
from night_learner import restore,setup,publish,torch

def main():
    if not (LOG/"supervisor.json").exists():raise RuntimeError("wait for training shutdown")
    cp=restore(MODEL/"latest.pt");dev=cp["bests"]["full"]
    idx=read(MODEL/"full-best/index.json");assert idx["update"]==dev["u"] and idx["weights"]==dev["weights"]
    last=restore(assets.verify(idx["files"]["latest.pt"]));assert last["weights"]==dev["weights"] and last["u"]==dev["u"]
    torch.set_num_threads(1)
    db,h,*_=setup(restore(assets.verify(INDEX["initial"]["source"])))
    h.phase_at(8213);assert h.rho==0
    export=MODEL/"sealed-latest";export.mkdir(exist_ok=True)
    h.net.load_state_dict(cp["model"]);publish(db,h,export)
    assert assets.sha(export/"capacity.bin")==cp["weights"]
    save(LOG/"sealed.json",dict(update=cp["u"],weights=cp["weights"],bests=cp["bests"],rank0=cp["initial_rank"],
            latest=assets.entry(MODEL/"latest.pt"),export=assets.entry(export/"capacity.bin"),regression_streak=cp["streak"],
            supervisor=read(LOG/"supervisor.json"),finished=time.time()))
if __name__=="__main__":main()
