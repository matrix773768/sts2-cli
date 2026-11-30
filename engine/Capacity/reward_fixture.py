"""Stage a terminal-only driver in its own crate and score its real rollout file."""
import json
import shutil
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[3]/"rep3d-build"
SRC=BASE/"reward-fixture-engine"


def stage():
    shutil.copytree(BASE/"engine",SRC,dirs_exist_ok=True)
    p=SRC/"Cargo.toml"
    p.write_text(p.read_text().replace("name='rep3d'","name='rep3d-reward-fixture'"))
    p=SRC/"src/entity_input/frame.rs"
    s=p.read_text().replace("Self::from_environment(Environment::new(seed))","""let mut env=Environment::new(seed);
        env.rm.debug_park_at_act_entrance(3,32).unwrap();
        let map=env.rm.run_state.current_act_map.as_ref().unwrap();
        let first=map.point(map.boss.unwrap()).coord;
        let prev=map.points_in_row(first.row-1)[0].coord;
        env.rm.debug_place_on_map(3,prev,vec![prev],prev.row,44).unwrap();
        Self::from_environment(env)""")
    p.write_text(s.replace("self.env.apply_public_action(a, before.combat.as_ref())?;",
        """if before.combat.is_some() { self.env.rm.resolve_combat_fast(0.,true); }
        else { self.env.apply_public_action(a, None)?; }"""))


def verify():
    from throughput import EXE, WORK, OUT, EXP, prior, collect, np
    exe=EXE.with_name("rep3d-reward-fixture.exe")
    d=BASE/"reward-fixture";d.mkdir(exist_ok=True)
    for f in ("capacity.json","capacity.bin"):shutil.copyfile(WORK/"B2"/f,d/f)
    static=np.asarray([r[1] for r in json.loads((WORK/"dataset.json").read_bytes())["rows"]])
    proof=[]
    for seed in (81000000,81000001):
        for boundary in ("historical","nonfinal"):
            job=dict(seed=seed,rng=seed,sample=True,reward="fw-early/"+boundary+"-v1")
            rows,data,_=collect(d,[job],exe,static)
            row=rows[0]
            assert row["pass"]==[3,4] and row["status"]=="Victory" and len(data)==4,row
            rewards=[d[7] for d in data]
            expected=[.002,.05 if boundary=="nonfinal" else 0.,.002,1.]
            np.testing.assert_allclose(rewards,expected)
            values=[d[6] for d in data]
            adv=np.array(expected)-values+np.r_[values[1:],0.]
            for i in range(2,-1,-1):adv[i]+=.97*adv[i+1]
            adv[2]=sum(expected[2:])-values[2]
            adv[0]=sum(expected[:2])+values[2]-values[0]+.97*adv[2]
            np.testing.assert_allclose(adv,[d[8] for d in data],atol=1e-7)
            proof.append(dict(seed=seed,boundary=boundary,stages=row["pass"],rewards=rewards,
                              advantages=adv.tolist(),values=values,status=row["status"],actions=row["actions_hash"]))
        assert proof[-1]["actions"]==proof[-2]["actions"]
    prior.save(OUT/"reward.json",proof)

if __name__=="__main__":
    if sys.argv[1:]==["stage"]:stage()
    else:verify()
