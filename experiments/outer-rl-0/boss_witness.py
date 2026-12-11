"""Engineering-only full-health death-build evidence for the frozen no-Z contract."""
from hashlib import sha256
import os

from rl_natural import JOB, open_pin, pin, read, save, p, write_gzip
from rl_backend import TP8
from act2_query import Standard
from ov_collect import PERSISTENT, boss_z
from official20 import ARM


def main():
    os.environ.update(TP8_ARM="o96",TP8_AUDIT="1",TP6_MODE="reference",TP71_QUEUE="0")
    out=JOB/"terminal-witness"
    out.mkdir(exist_ok=False)
    spec=read(JOB/"backend.json")
    verifier=read(TP8/"verifier-s8bound/artifact.json")["binary"]
    proof=Standard(out,open_pin(spec["collector"]),open_pin(verifier))
    witnesses={}
    try:
        folder=JOB/"panels/pilot"
        for seed in read(folder/"plan.json")["seeds"]:
            src=read(folder/f"{seed}.receipt.json")["file"]
            w=read(open_pin(src))["world"]
            act=w["ov_end"]["act"]
            if w["status"]!="Death" or act in witnesses:
                continue
            final=w["settled"][-1]
            if act==2 and final["boss"]!=2:
                continue
            boss=w["boss"] if act==1 else final["enc"]
            key=int.from_bytes(sha256(f"outer-rl-0/witness/{seed}".encode()).digest()[:8],"big")
            q=dict(prefix=w["tape"],enc=boss,hp="full",key=key,terminal=True,act2_standard=act==2)
            if act==1:
                world,data=proof.collect_battle(seed,q,ARM)
                r=proof.prove_battle(seed,q,ARM,world,data)
                assert r["verified"] and r["entry"]["entry_hp"]==w["ov_end"]["max"]
                assert all(r["entry"]["source"][k]==w["ov_end"][k] for k in PERSISTENT)
                physical=r["actual_proof"].get("ov_enemies",[])
                assert physical==world.get("ov_enemies",[])
                z=boss_z(boss,r["entry"]["boss_roster"],physical,r["win"])
                file=out/"act1.json.gz"
                write_gzip(file,r)
                witnesses[act]=dict(seed=seed,boss=boss,source=src,full=pin(file),z=z)
            else:
                response,=proof.check.check([p.full(seed,task="C",open=True,outer_query=q,paired_audit=[])])
                assert response["status"]=="UnsupportedEntry" and response["reason"]=="act2_terminal_context_unsupported",response
                witnesses[act]=dict(seed=seed,boss=boss,source=src,reason=response["reason"],query_key=key)
            if len(witnesses)==2:
                break
    finally:
        proof.close()
    assert len(witnesses)==2
    save(out/"result.json",dict(witnesses={str(k):v for k,v in witnesses.items()},training_label=False,verifier=verifier))


if __name__=="__main__":
    main()
