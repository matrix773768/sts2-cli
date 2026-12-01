from pathlib import Path
import hashlib,json,gzip,subprocess,time,sys,shutil,concurrent.futures,os
SOURCE=Path(__file__).resolve().parent
REPO=SOURCE.parents[1]
HERE=Path(os.environ.get("REP4C_OUTPUT",SOURCE)).resolve()
W=Path(os.environ.get("REP4C_WORK",REPO.parent/"rep4c-work")).resolve()
B=REPO.parent/"rep4b1-work/ready-best"
F=W/"fw5a.f32"
MIX=W/"target/release/mixed.exe"
FW5=REPO.parent/"fw5-build/target/release/fw5.exe"
REP=REPO.parent/"rep0-probe-build/target/release/rep4a1.exe"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1,allow_nan=False),encoding="utf8")
def read(p):return json.loads(p.read_bytes())
def rows(group):
    for path in sorted((HERE/group).glob("*.gz")):
        with gzip.open(path,"rt",encoding="utf8") as stream:
            for line in stream:yield json.loads(line)
def stage(name,jobs,n=8,binary=MIX):
    start=time.monotonic()
    dst=HERE/name
    dst.mkdir(exist_ok=True)
    def shard(i):
        subset=list(enumerate(jobs))[i::n]
        inp=W/f"{name}-{i}.jsonl"
        inp.write_bytes(b"".join(json.dumps(j,separators=(",",":")).encode()+b"\n" for _,j in subset))
        with inp.open("rb") as feed,(W/f"{name}-{i}.err").open("wb") as err,gzip.open(dst/f"{i:02}.gz","wb",compresslevel=5) as out:
            with subprocess.Popen([binary,B,F],stdin=feed,stdout=subprocess.PIPE,stderr=err) as proc:
                for (k,j),line in zip(subset,proc.stdout,strict=True):
                    r=json.loads(line)
                    assert [r[a] for a in ("seed","arm","rng")]==[j[a] for a in ("seed","arm","rng")]
                    r["job"]=k
                    if "root_id" in j:r.update(root_id=j["root_id"],rep=j.get("rep"),forced=j.get("forced"))
                    out.write(json.dumps(r,separators=(",",":"),allow_nan=False).encode()+b"\n")
                assert proc.wait()==0
        return len(subset)
    with concurrent.futures.ThreadPoolExecutor(n) as pool:
        counts=list(pool.map(shard,range(n)))
    assert sum(counts)==len(jobs)
    save(dst/"budget.json",dict(episodes=len(jobs),workers=n,wall_s=time.monotonic()-start))
    print(name,len(jobs),time.monotonic()-start,flush=True)
def job(seed,arm,sample=False,**extra):return dict(seed=seed,rng=seed+43810,arm=arm,sample=sample,**extra)
def lock():
    import torch
    p=REPO/"experiments/m1-core-fw5/A/latest.pt"
    cp=torch.load(p,map_location="cpu",weights_only=False)
    sys.path.insert(0,str(REPO/"experiments/m1-core-fw1"))
    from ppo import Policy
    f=Policy();f.load_state_dict(cp["model"]);f.export(F)
    b=read(REPO/"experiments/m1-rep-4b1/recovery.json")["ready"]
    assert sha(B/"latest.pt")==b["checkpoint"] and sha(B/"capacity.bin")==b["weights"]
    assert cp["state"]["update"]==1228
    assert sha(p)=="df9207a116824a3c439dca59636d77c07818afded1beec19dabea9b0bd45d2d8"
    assert sha(F)=="6f27cb0cd8755593ae66207d9c63ef0fbd9937730f91d46962a6cf1264d174f3"
    save(HERE/"lock.json",dict(start="691519c571b33beb779402c8d983ec79de4ac8df",B=b["checkpoint"],Bweights=b["weights"],
        F=sha(p),Fweights=sha(F),Fupdate=1228,Fdecisions=cp["state"]["total"],F_engine=sha(FW5),B_engine=sha(REP),mixed=sha(MIX),
        greedy=[184610000,512],sample=[184620000,256],reference_selection="Validated arm with highest greedy mean floor; use same stochastic sampling contract; explicitly check returned stochastic performance.",
        roots="Select before continuation outcomes. Manual examples plus distinct new BB worlds, 24 per primary class. Card compares highest-probability offered card vs skip.",
        intervals="Paired percentile bootstrap over world or over root, 95%, 10000 draws; per-root paired replicates for MC differences."))
def acceptance():
    lock()
    seeds=[84700000,84700012,*range(184600000,184600010)]
    cases=[job(s,arm,sm,audit=s in seeds[:2] and arm=="BB" and not sm) for s in seeds for arm in ("BB","FF") for sm in (False,True)]
    stage("homogeneous",cases,4)
    compare_reference(seeds)
def compare_reference(seeds):
    results={(r["seed"],r["arm"],r["sample"]):r for r in rows("homogeneous")}
    proofs=[];original=[]
    for arm in ("BB","FF"):
        base=W/("reference-"+arm);base.mkdir(exist_ok=True)
        for sm in (False,True):
            jobs=[dict(seed=s,rng=s+43810,task="A",sample=sm,reward="fw-early/nonfinal-v1",prefix=[],contract="repair",mode="stochastic" if sm else "greedy") for s in seeds]
            if arm=="BB":
                for j in jobs:j.pop("prefix")
            save(base/"jobs.json",jobs)
            if arm=="BB":
                for file in ("capacity.bin","capacity.json"):shutil.copyfile(B/file,base/file)
                subprocess.run([REP,"collect",REPO/"experiments",base],check=True,stdout=subprocess.DEVNULL)
                orig=read(base/"episodes.json")
                subprocess.run([W/"target/release/golden.exe","collect",REPO/"experiments",base],check=True,stdout=subprocess.DEVNULL)
                traces=read(base/"episodes.json")
                for a,r in zip(orig,traces):
                    assert all(a[k]==r[k] for k in ("steps","status","floor","actions_hash","reward","act","boss","pass"))
            else:
                out=subprocess.check_output([FW5,F,base/"jobs.json",base/"unused.bin"])
                traces=[json.loads(l) for l in out.splitlines()]
            for r in traces:
                x=results[r["seed"],arm,sm];tape=[t[0] for t in x["trace"]]
                assert r["tape" if arm=="BB" else "actions"]==tape,(r["seed"],arm,sm)
                assert (r["status"],r["floor"],r["act"])==(x["status"],x["floor"],x["act"])
                if arm=="BB":assert abs(r["reward"]-x["reward"])<1e-6
                key="tape" if arm=="BB" else "actions"
                original.append(dict(seed=r["seed"],arm=arm,sample=sm,status=r["status"],floor=r["floor"],act=r["act"],
                    physical_actions=r[key],original_reward=r["reward"] if arm=="BB" else None))
                proofs.append([r["seed"],arm,sm,len(tape),x["hash"]])
    for seed,digest in zip(seeds[:2],["62852404dd57c8d8","5335189cffde6c14"]):
        assert results[seed,"BB",False]["hash"]==digest,(seed,results[seed,"BB",False]["hash"])
    save(HERE/"homogeneous.json",proofs)
    save(HERE/"reference.json",original)
if __name__=="__main__":
    acceptance()
    for name,start,n,arms,sample in [("greedy",184610000,512,["BB","BF","FB","FF","CC"],False),("stochastic",184620000,256,["BB","BF","FB","FF"],True)]:
        stage(name,[job(i,arm,sample) for i in range(start,start+n) for arm in arms])
