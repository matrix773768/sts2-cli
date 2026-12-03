"""Load the complete frozen pool once. Run short independent performance phases."""
import importlib,sys,time,traceback
from perf_env import *
def main():
    begin=time.time()
    checkpoint=assets.verify(source())
    pool=load_training(196608)
    assert len(pool)==229345
    panel=historical_panel()
    emit("load",dict(worlds=len(pool),elapsed_s=time.time()-begin,checkpoint=source(),panel_natural=len(panel[0]),panel_menus=len(panel[3])))
    print("loaded",time.time(),flush=True)
    for phase in ["profile_run","variants","contention"]:
        marker=LOG/(phase+".ready")
        while "--follow" in sys.argv and not marker.exists() and time.time()<DEADLINE-80:time.sleep(1)
        if time.time()>DEADLINE-80:break
        try:
            importlib.invalidate_caches()
            importlib.import_module(phase).run(pool,panel,checkpoint)
        except Exception:
            traceback.print_exc();raise
        print("finished",phase,time.time(),flush=True)
if __name__=="__main__":main()
