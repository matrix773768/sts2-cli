"""Replay one already-acquired development world to check the deployment entry point."""
from settings import *
from native_panels import deployed
def main():
    bind()
    w=START+7
    native.produce("integration",w,1,deployed({"B-large":assets.entry(baseline())}))
    rows=zipped(DATA/"integration"/f"{w}.json.gz")["rows"]
    old=zipped(DATA/"natural"/f"{START}.json.gz")["rows"][7]
    assert old["world"]==w and old["split"]=="dev"
    a,b=rows
    assert (a["status"],a["end"],a["steps"])==(old["status"],old["end"],old["steps"])
    assert b["world"]==w and b["arm"]=="B-large" and b["inference_ns"]>0
    p=DATA/"integration"/f"{w}.json.gz"
    save(OUT/"integration-check.json",dict(native_replay=assets.entry(p),world=w,split="new development",
        rep5_end_and_status_match=True,baseline_inference_requests=len(b["picks"]),outside_training_and_native_estimates=True))
if __name__=="__main__":main()
