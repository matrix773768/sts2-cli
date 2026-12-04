"""Run the clean timing panels serially after all builds and exploratory measurements drain."""
from host import HERE,OUT
from pathlib import Path
import subprocess,sys,json,time
def main():
    for name in ["engine_micro","build_meter","batch_inference","scale"]:
        p=OUT/(name+"-host.json")
        while not p.exists() or (name=="build_meter" and p.stat().st_mtime<(HERE/"build_meter.py").stat().st_mtime):
            time.sleep(1)
        record=json.loads(p.read_bytes())
        complete=record["exit"]==0
        if name=="engine_micro" and not complete:
            rows=json.loads((OUT/"engine-micro.json").read_bytes())
            complete=all({v["engine"] for v in rows if v["rep"]==i}=={"spireborn","mentor","project"} for i in range(3))
        assert record["drained"] and complete,(name,record["exit"])
    for module in ["steady_scale.py","profile_layers.py"]:
        subprocess.run([sys.executable,"-u",HERE/module],check=True)
if __name__=="__main__":main()
