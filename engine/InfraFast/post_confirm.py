"""Time the actual pipe payload shape without either model, and repeat the GPU test after other work ends."""
from host import OUT,REPO,HERE,job_cpu
import subprocess,time,json,gzip,os,tempfile,orjson
from pathlib import Path
def run():
    gate=OUT/"final_suite-host.json"
    while not gate.exists() or json.loads(gate.read_bytes())["exit"]!=0: time.sleep(2)
    raw=REPO.parent/"sts2-assets/experiment-logs/infra-fast-0"
    exe=REPO.parent/"sts2-assets/engine-builds/infra-fast-meter-v1/pipe.exe"
    bins=next((REPO.parent/"infra3a-tools/build-rustup/toolchains").glob("*/bin"))
    subprocess.run([bins/"rustc.exe","-O","-C","linker="+str(next(bins.parent.rglob("*gcc.exe"))),HERE/"pipe.rs","-o",exe],check=True)
    result=[]
    for rep in range(3):
        for k in (["U","A","K1","B"] if rep%2==0 else ["B","K1","A","U"]):
            blob=gzip.decompress((raw/f"rpc-{k}.jsonl.gz").read_bytes())
            lines=blob.splitlines(keepends=True)
            requests=lines[::2];replies=lines[1::2]
            with tempfile.TemporaryDirectory() as tmp:
                fixture=Path(tmp)/"packets";fixture.write_bytes(blob)
                proc=subprocess.Popen([exe,fixture,"10"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
                assert proc.stdout.readline()==b"READY\n"
                t=time.perf_counter();c=job_cpu()
                for _ in range(10):
                    for q,a in zip(requests,replies):
                        got=proc.stdout.readline();assert q==got
                        proc.stdin.write(a);proc.stdin.flush()
                assert proc.wait()==0
                elapsed=time.perf_counter()-t;cpu=job_cpu()-c
                t=time.perf_counter();py=time.thread_time()
                for _ in range(10):
                    for q,a in zip(requests,replies):
                        orjson.loads(q);orjson.dumps(orjson.loads(a))
                result.append(dict(arm=k,rep=rep,calls=len(requests)*10,bytes=len(blob)*10,pipe_wall=elapsed,pipe_job_cpu=cpu,codec_wall=time.perf_counter()-t,codec_thread_cpu=time.thread_time()-py))
    (OUT/"pipe-and-codec.json").write_text(json.dumps(result))
    env=dict(os.environ,FAST_BATCH_REVERSE="1")
    subprocess.run([REPO.parent/"rep3e-build/venv/Scripts/python.exe",HERE/"batch_inference.py","worker"],env=env,check=True)
if __name__=="__main__":run()
