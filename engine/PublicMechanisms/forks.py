"""Replay each Body Slam target as a distinct legal branch from three historical frames."""
import json
import re
import shutil
import subprocess
import time
from probe_build import BUILD,OUT,LOG,REPO,assets

def main():
    probes=json.loads((OUT/"numeric.json").read_bytes())
    src=assets.verify(probes["R0"]["episodes"])
    frames=json.loads(src.read_bytes())[0]["detail"]
    job=json.loads((src.parent/"jobs.json").read_bytes())[0]
    dst=LOG/("fork-"+str(time.time_ns()));dst.mkdir()
    for name in ("capacity.json","capacity.bin"):shutil.copyfile(src.parent/name,dst/name)
    tasks=[];items=[]
    for n in (5,12,13):
        f=frames[n]
        for i,menu in enumerate(f["menu"]):
            m=re.fullmatch(r"PlayCard \{ hand_idx: (\d+), target: Some\((\d+)\) \}",menu)
            if not m or f["board"]["hand"][int(m[1])]["kind"]!="BodySlam":continue
            physical=f["physical"][i][2]
            tasks.append(dict(job,force=job["force"][:n]+[physical]))
            items.append((n,i,int(m[2])))
    (dst/"jobs.json").write_text(json.dumps(tasks))
    subprocess.run([BUILD/"target/release/rep4a1.exe","collect",REPO/"experiments",dst],check=True)
    evidence=[]
    for ep,(n,i,t) in zip(json.loads((dst/"episodes.json").read_bytes()),items):
        before,after=ep["detail"][n:n+2]
        f=frames[n]
        assert f["board"]==before["board"] and before["chosen"]==i
        hp=f["board"]["enemies"][t]["hp"];final=after["board"]["enemies"][t]["hp"]
        scores={}
        for arm,data in probes.items():
            v=json.loads(assets.verify(data["episodes"]).read_bytes())[0]["detail"][n]
            assert v["menu"]==f["menu"] and v["physical"][i][2]==f["physical"][i][2] and v["board"]==f["board"]
            scores[arm]=dict(raw=v["logits"][i],rank=1+sum(x>v["logits"][i] for x in v["logits"]))
        evidence.append(dict(frame=n,block=f["board"]["block"],energy=f["board"]["energy"],target=t,physical=f["physical"][i][2],
                             hp_before=hp,hp_after=final,damage=hp-max(0,final),model=scores))
    (OUT/"legal-forks.json").write_text(json.dumps(dict(rows=evidence,replay=assets.entry(dst/"episodes.json")),indent=2))
if __name__=="__main__":main()
