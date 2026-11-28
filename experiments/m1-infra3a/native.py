"""Contemporaneous reference for a different version and behavior policy."""
import argparse, hashlib, json, os, pathlib, sys, time
p=argparse.ArgumentParser()
p.add_argument("host",type=pathlib.Path)
p.add_argument("dotnet",type=pathlib.Path)
p.add_argument("lib",type=pathlib.Path)
p.add_argument("output",type=pathlib.Path)
a=p.parse_args()
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"python"))
import headless_runtime, play_full_run
headless_runtime.ENGINE=a.host.resolve()
os.environ.update(STS2_DOTNET=str(a.dotnet.resolve()),STS2_LIB=str(a.lib.resolve()),STS2_DOTNET_VERSION="9.0.7")
rows=[]
for i in range(4):
    start=time.perf_counter()
    row=play_full_run.play_run(f"INFRA3A{1000+i}","Ironclad",verbose=False,log=False)
    rows.append(dict(row,seconds=time.perf_counter()-start))
a.output.write_text(json.dumps({"host_sha256":hashlib.sha256(a.host.read_bytes()).hexdigest(),"runs":rows},indent=2))
