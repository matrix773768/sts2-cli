"""Time native and Python layers on common Act I worlds and compare complete decisions with frozen binaries."""
from host import HERE,REPO,OUT,job_cpu
from build_meter import DEST,TYPES
from collections import defaultdict
from contextlib import contextmanager
import tempfile,shutil,subprocess,os,sys,json,gzip,time,hashlib
sys.path.insert(0,str(HERE.parent/"BoundaryProbe"))
import panels as p
import study,runtime_gate
os.environ.pop("REP12B_QUIET",None)
j=p.orjson
class Clock:
    def __init__(self):
        self.data=defaultdict(lambda:[0,0,0]);self.stack=[];self.value_calls=0;self.value_prefix=""
    @contextmanager
    def phase(self,k):
        sub=[0,0];self.stack.append(sub)
        a,b=time.perf_counter_ns(),time.thread_time_ns()
        try:yield
        finally:
            w,c=time.perf_counter_ns()-a,time.thread_time_ns()-b
            self.stack.pop()
            v=self.data[k];v[0]+=1;v[1]+=w-sub[0];v[2]+=c-sub[1]
            if self.stack:self.stack[-1][0]+=w;self.stack[-1][1]+=c
    def wrap(self,cls,name,tag):
        old=getattr(cls,name)
        def wrapper(*args,**kwargs):
            if tag=="C_batch_pack_unpack":
                self.value_prefix="probe_" if self.value_calls else "base_"
                self.value_calls+=1
            label=(self.value_prefix+tag) if tag.startswith("C_") else tag
            with self.phase(label):return old(*args,**kwargs)
        setattr(cls,name,wrapper)
        return lambda:setattr(cls,name,old)

def execute(arm,first,count,profile):
    clk=Clock();undo=[];ticks=clk.phase
    begin=time.perf_counter();cpu=job_cpu()
    with ticks("python_models_load"):
        outer=p.native.scorer()
        combo=None
        if arm in ("K1","U"):
            pol=study.Policy("K1" if arm=="K1" else "A");runtime_gate.apply(pol,p.read(study.OUT/"final-seal.json"))
            jobs=[pol.job(p.full(i,infer=True,extended=True)) for i in range(first,first+count)]
            ref=pol.exe;sc=pol.value;combo=pol.actor
        else:
            ref,alpha,limit,probe=p.policy(arm)
            jobs=[p.full(i,infer=True,extended=True,search=True,open=True,transition_limit=limit,probe=probe) for i in range(first,first+count)]
            sc=p.value()
        judge=p.Judge(sc,.1 if arm=="B" else 0) if sc else None
    if profile:
        if sc:
            undo.extend([clk.wrap(sc.model,"forward","C_forward"),clk.wrap(p.exact_score.PublicRows,"encode","C_public_rows"),clk.wrap(sc,"values","C_batch_pack_unpack")])
        undo.append(clk.wrap(sys.modules[p.Judge.__module__],"best_expectation","probability_best_single"))
        if combo:undo.extend([clk.wrap(combo.scorer.net,"forward","combo_forward"),clk.wrap(combo.scorer,"predict","combo_tensors")])
    counts=defaultdict(int);digest=hashlib.sha256();packets=[]
    with tempfile.TemporaryDirectory() as directory:
        from pathlib import Path
        d=Path(directory)
        with ticks("copy_models_write_jobs"):
            for n in ("capacity.bin","capacity.json"):shutil.copyfile(p.native.W/n,d/n)
            (d/"jobs.json").write_bytes(j.dumps(jobs))
        exe=DEST/"target/release"/("rep12b.exe" if arm=="K1" else "rep12c.exe") if profile else ref
        with ticks("process_start"):
            proc=subprocess.Popen([exe,"collect",REPO/"experiments",d],cwd=REPO,env=dict(os.environ,REP6B_OUTSIDE=str(p.native.OUTSIDE),FAST_METER=str(d/"meter.json")),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            while True:
                with ticks("wait_native_and_read_pipe"):line=proc.stdout.readline()
                if not line:break
                if not line.startswith(b"{"):continue
                counts["request_bytes"]+=len(line)
                with ticks("decode_rpc"):q=j.loads(line)
                if "organize" in q:
                    with ticks("combo_organize"):ans=combo(q["organize"],q)
                elif "c_menu" in q:
                    clk.value_calls=0
                    with ticks("C_judge"):
                        if arm=="K1":
                            ends=[v["end"] for v in q["c_menu"]];values=sc.values(ends,q["deck"])
                            live=[i for i,b in enumerate(ends) if not b.get("terminal") or b["hp"]>0] or list(range(len(ends)))
                            ans=max(live,key=values.__getitem__);counts["base_rows"]+=sum(not b.get("terminal") for b in ends)
                            digest.update(j.dumps(values))
                        else:
                            ans=judge(q)
                            row=judge.rows[-1]
                            for k,v in row["cost"].items():counts[k]+=v
                            digest.update(j.dumps([row["raw"],row["probe"]]))
                else:
                    with ticks("outside_policy"):ans=outer(q)
                with ticks("verification_digest"):
                    if arm=="A" and not q.get("approx_packets"):q.pop("approx_packets",None)
                    digest.update(j.dumps(q,option=j.OPT_SORT_KEYS));digest.update(j.dumps(ans))
                with ticks("encode_write_reply"):
                    buf=j.dumps(ans)+b"\n";counts["response_bytes"]+=len(buf)
                    proc.stdin.write(buf);proc.stdin.flush()
                if profile and first==4290300000 and len(packets)<48:
                    packets.append((line,buf))
            if proc.wait():raise RuntimeError(proc.stderr.read()[-3000:])
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
        with ticks("read_episodes"):
            payload=(d/"episodes.json").read_bytes()
        with ticks("decode_episodes"):
            raw=j.loads(payload)
        counts["episodes_bytes"]=len(payload)
        if profile:native=dict(zip(TYPES,j.loads((d/"meter.json").read_bytes())))
    for fn in undo:fn()
    with ticks("verification_digest"):
        for w in raw:
            for menu in w.get("search_log",[]):
                digest.update(j.dumps({k:v for k,v in menu.items() if k not in ("generation_ns","inference_ns")},option=j.OPT_SORT_KEYS))
    with ticks("compact_physical_tape"):traj=[p.native.compact(w) for w in raw]
    audit_cpu=job_cpu()
    with ticks("independent_native_audit"):proof=p.tape_audit.verify(traj,p.AUDIT)
    audit_cpu=job_cpu()-audit_cpu
    with ticks("compress_write_log"):
        path=REPO.parent/"sts2-assets/experiment-logs/infra-fast-0"/f"production-{arm}-{first}-{'meter' if profile else 'frozen'}.json.gz"
        path.parent.mkdir(parents=True,exist_ok=True)
        if arm in ("A","B"):
            cursor=0;menus=[]
            for w in raw:
                counters,ms,cursor=p.menu_records(w,judge,cursor,True);menus.append(ms)
            assert len(judge.rows)==cursor
        else:menus=[study.pack_menus(w) for w in raw]
        path.write_bytes(gzip.compress(j.dumps([traj,proof,menus]),1))
    wall=time.perf_counter()-begin;used=job_cpu()-cpu
    if packets:
        with gzip.open(path.parent/f"rpc-{arm}.jsonl.gz","wb") as f:
            for query,reply in packets:f.write(query);f.write(reply)
    return dict(arm=arm,first=first,worlds=count,instrumented=profile,wall=wall,cpu=used,audit_cpu=audit_cpu,python=clk.data,native=native if profile else {},counts=counts,query_digest=digest.hexdigest(),log=str(path.name),results=[[r["world"],r["hash"],r["status"],r["settlements"]] for r in proof])
def main():
    for i in range(4):
        for arm in (["A","K1","B","U"] if i%2==0 else ["U","B","K1","A"]):
            path=OUT/f"layers-{arm}-{i}.json"
            if path.exists():continue
            pair=[execute(arm,4290300000+4*i,4,on) for on in ([False,True] if i%2==0 else [True,False])]
            a,b=pair
            assert a["query_digest"]==b["query_digest"] and a["results"]==b["results"],(arm,i,a["query_digest"],b["query_digest"])
            path.write_bytes(j.dumps(pair))
            print(arm,i,flush=True)
if __name__=="__main__":main()
