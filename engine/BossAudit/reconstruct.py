"""Recover selected single-generation episode identities against the night SHA commitments."""
import hashlib
import json
import random
from collections import Counter
from evaluate import job, pool, run, save, MODELS, WORK, assets
from prepare import NIGHT, base, read, read_checkpoint, groups_for
from pacing import PacedDraw
from train_support import root_key

def main():
    verified=[]
    from policy import setup, publish
    db,heads,*_=setup()
    checkpoints=[("start","u36"),("mechanism-best","mechanism"),("combat-best","combat")]
    checkpoints.extend((p.stem,p.stem) for p in sorted(NIGHT.glob("milestone-*.pt")) if p.stem!="milestone-5120")
    for cpname,model in checkpoints:
        cp=read_checkpoint(NIGHT/(cpname+".pt"))
        state=cp["state"]
        if model not in MODELS:
            path=WORK/model
            path.mkdir(exist_ok=True)
            heads.net.load_state_dict(cp["model"])
            publish(db,heads,path)
            MODELS[model]={"weights":assets.entry(path/"capacity.bin"),"meta":assets.entry(path/"capacity.json")}
        u=cp["ppo_steps"]+1
        ledger=read(NIGHT/f"update-{u:06}.json")
        assert state["weights"]==MODELS[model]["weights"]["sha256"]==ledger["generation"]
        rng=random.Random()
        rng.setstate(cp["rng"])
        draw=PacedDraw(groups_for(state,final_bank=True),state,rng)
        steps=0
        ids=[]
        bosses=[]
        with pool(model,label="-historical") as w:
            while steps<4096:
                count=min(64,max(8,(4096-steps+20)//21))
                jobs=[]
                for _ in range(count):
                    j=job(draw.get(),sample=True)
                    j["rng"]=rng.getrandbits(63)
                    jobs.append(j)
                for j,r in zip(jobs,run(w,jobs)):
                    if r["valid"]:steps+=r["steps"]
                    ids.append([j["id"],j["seed"],root_key(j),j["enc"],r["build_id"],r["status"],r["steps"],r["actions_hash"],r["forecast"]])
                    if j["boss"]:
                        bosses.append(dict(r,id=j["id"],stage=j["boss"],enc=j["enc"],update=u))
        digest=hashlib.sha256(json.dumps(ids,separators=(",",":")).encode()).hexdigest()
        assert digest==ledger["rollout_sha256"] and steps==ledger["executed"],u
        verified.extend(bosses)
        print(u,len(ids),len(bosses),digest,flush=True)
    save("reconstructed.json.gz",verified)
if __name__=="__main__":main()
