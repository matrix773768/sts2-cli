"""IPC for frozen outside policy, search scoring and actual native executions."""
from identity import *
import concurrent.futures,subprocess,tempfile,shutil,orjson,numpy as np
sys.path.insert(0,str(HERE.parent/"OpenCombatSearch"))
import runner as previous
from runner import native,panel,Score,full,torch,assets
torch.set_num_threads(1)
TEACH=ASSET/"engine-builds/rep12b-teacher-v1/target/release/rep12b.exe"
def binary(tag):return ASSET/"engine-builds"/("rep12b-"+tag)/"target/release/rep12b.exe"
def dump(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+".writing")
    raw=orjson.dumps(v,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    tmp.write_bytes(gzip.compress(raw,1) if p.suffix==".gz" else raw);os.replace(tmp,p)
def load(p):return orjson.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def simulate(jobs,exe,outer=None,value=None,organize=None,force_pick=None):
    with tempfile.TemporaryDirectory(dir=LOG) as temporary:
        d=Path(temporary)
        for n in ("capacity.bin","capacity.json"):shutil.copyfile(native.W/n,d/n)
        (d/"jobs.json").write_bytes(orjson.dumps(jobs));scores=[]
        with (d/"err").open("wb") as err,subprocess.Popen([exe,"collect",REPO/"experiments",d],cwd=REPO,env=dict(os.environ,REP6B_OUTSIDE=str(native.OUTSIDE)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err) as proc:
            try:
                for line in proc.stdout:
                    if not line.startswith(b"{"):continue
                    q=orjson.loads(line)
                    if "organize" in q:
                        ans=organize(q["organize"],q)
                    elif "c_menu" in q:
                        tick=time.perf_counter_ns();ends=[o["end"] for o in q["c_menu"]]
                        w=value.values(ends,q["deck"])
                        live=[i for i,b in enumerate(ends) if b.get("terminal") is not True or b["hp"]>0] or list(range(len(w)))
                        ans=max(live,key=w.__getitem__) if force_pick is None else force_pick(q)
                        scores.append((w,int(ans),time.perf_counter_ns()-tick))
                    else:ans=outer(q)
                    proc.stdin.write(orjson.dumps(ans)+b"\n");proc.stdin.flush()
                if proc.wait():
                    key=f"failure-{time.time_ns()}";(LOG/(key+".json")).write_bytes(orjson.dumps(jobs))
                    shutil.copyfile(d/"err",LOG/(key+".txt"));raise RuntimeError(key)
            finally:
                if proc.poll() is None:proc.kill()
        worlds=orjson.loads((d/"episodes.json").read_bytes())
        it=iter(scores)
        for w in worlds:
            for m in w.get("search_log",[]):
                if "chosen" in m or "score_only" in m:
                    ws,idx,clock=next(it);assert idx==m.get("chosen",m.get("score_only"));m.update(w=ws,inference_ns=clock)
        assert next(it,None) is None
        return worlds
