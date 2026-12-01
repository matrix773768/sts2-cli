"""Produce, verify, and index an experiment under a fresh local asset ID."""
import argparse
import json
import subprocess
import time
from pathlib import Path
from build import build, WORK, HERE
from check import jobs
from panel import panel
from produce import assets, produce, load_lines, write_json

def run(dataset,results,rebuild):
    scratch=assets.resolve("experiment-logs/"+dataset)
    scratch.mkdir(parents=True,exist_ok=False)
    if results.exists():raise FileExistsError(results)
    if rebuild:build()
    exe=WORK/"target/release/rep7a.exe"
    native=scratch/"trees.jsonl"
    proof=scratch/"proof.jsonl"
    roots=panel()
    write_json(scratch/"panel.json",roots)
    start=time.perf_counter()
    subprocess.run([exe,scratch/"panel.json",native],check=True)
    wall=time.perf_counter()-start
    write_json(scratch/"verify.json",jobs(load_lines(native)))
    start=time.perf_counter()
    subprocess.run([exe,scratch/"verify.json",proof],check=True)
    qa=time.perf_counter()-start
    produce(native,proof,dataset,results,wall)
    write_json(results/"native.json",dict(seconds=wall,validation_seconds=qa,
               executable_sha256=assets.sha(exe),raw=assets.entry(native),proof=assets.entry(proof)))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("dataset")
    parser.add_argument("results",type=Path)
    parser.add_argument("--build",action="store_true")
    args=parser.parse_args()
    run(args.dataset,args.results,args.build)
