"""Verify published gzip evidence using the frozen reader and check interrupted writes."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-1.1")))
from stability_entry import ASSET, save
from bench import p
from host_pipeline import legacy_digest, publish_verified
from publisher import Publisher

ROOT=ASSET/"experiment-logs/throughput-3"
FULL_NAME=re.compile(r"p(?P<phase>[0-9]{2})-(?P<case>[0-9]{5})\.json\.gz\Z")


def verify_file(path, expected_digest=None):
    """Use the old gzip and JSON readers and the original semantic algorithm."""
    body=path.read_bytes()
    item=p.orjson.loads(gzip.decompress(body))
    proof=item["proof"]
    if proof["verified"] is not True or proof["invalid"]:
        raise ValueError("not a verified FULL outcome")
    actual=legacy_digest(proof)
    if item["digest"]!=actual or expected_digest is not None and actual!=expected_digest:
        raise ValueError("FULL semantic digest mismatch")
    file=dict(path=path.relative_to(ASSET).as_posix(),sha256=sha256(body).hexdigest(),bytes=len(body))
    return item, file


def identity(item):
    proof=item["proof"]
    return item["digest"],proof["seed"],proof["arm"],proof["query"]


def verify_identity(path, expected):
    item,file=verify_file(path,expected[0])
    if identity(item)!=expected:
        raise ValueError("proof has a foreign seed, strategy or query")
    return item,file


def scan(folder, expected, ledger_paths):
    """Keep crash orphans quarantined until an explicit recovery receipt exists."""
    committed={}
    for ledger in ledger_paths:
        for line in ledger.read_bytes().splitlines(keepends=True):
            if not line.endswith(b"\n"):
                break
            row=p.orjson.loads(line)
            ident=(row["phase"],row["id"])
            path=folder/f"p{ident[0]:02}-{ident[1]:05}.json.gz"
            if ident in committed or ident not in expected:
                raise ValueError("unexpected or repeated committed case")
            item,file=verify_identity(path,expected[ident])
            if file!=row["file"] or item["digest"]!=row["digest"]:
                raise ValueError("independent proof does not match the publication receipt")
            committed[ident]=file
    orphans=[]
    for path in sorted(folder.glob("*.json.gz")):
        match=FULL_NAME.fullmatch(path.name)
        if not match:
            continue
        ident=(int(match["phase"]),int(match["case"]))
        if ident in committed:
            continue
        if ident not in expected:
            raise ValueError("orphan does not belong to the frozen roster")
        item,file=verify_identity(path,expected[ident])
        orphans.append(dict(phase=ident[0],id=ident[1],digest=item["digest"],file=file,
                            seed=item["proof"]["seed"],query=item["proof"]["query"],
                            timing="only the complete gzip and proof receipt survived",counted=False))
    return dict(committed=len(committed),orphans=orphans,
                interrupted=[path.name for path in sorted(folder.glob("*.writing"))])


def crash(kind, folder, raw):
    folder=folder.resolve(strict=True)
    assert folder.parent.parent==ROOT.resolve(strict=True) and kind in {"interrupted-write","after-rename"}
    output=folder/"p00-00002.json.gz"
    def interrupted_publish(path, body, digest):
        if kind=="after-rename":
            publish_verified(path,body,digest)
        else:
            tmp=path.with_suffix(".json.gz.writing")
            with tmp.open("xb",buffering=0) as stream:
                stream.write(body[:len(body)//2])
        os._exit(37)
    json_body=gzip.decompress(raw)
    row=dict(id=2,phase=0,digest=p.orjson.loads(json_body)["digest"],stages={},host_cpu_cycles=[0,None])
    with (folder/"lane-00.jsonl").open("xb",buffering=0) as ledger:
        writer=Publisher(ledger,p.orjson.dumps,interrupted_publish,1)
        writer.submit(row,output,json_body)
        writer.close()
    raise AssertionError("injected publishing process exited without the interruption")


def deny(label, fn):
    try:
        fn()
    except (ValueError, EOFError, OSError) as failure:
        return dict(test=label,result="rejected",error=str(failure))
    raise AssertionError(f"negative fixture was accepted: {label}")


def fixtures(directory):
    recorded=ASSET/"experiment-logs/throughput-2/holdout-selected-first/p00-00000.json.gz"
    item, _=verify_file(recorded)
    raw=recorded.read_bytes()
    digest=item["digest"]
    frozen=identity(item)
    cases=[]
    directory.mkdir(parents=True,exist_ok=False)
    source=directory/"source.json.gz"
    source.write_bytes(raw)
    for name in ("interrupted-write","after-rename"):
        area=directory/name
        area.mkdir()
        proc=subprocess.run([sys.executable,"-B",__file__,"--crash",name,str(area),str(source)],capture_output=True)
        assert proc.returncode==37,proc.stderr
        found=scan(area,{(0,2):frozen},[area/"lane-00.jsonl"])
        assert found["committed"]==0
        if name=="after-rename":
            orphan,=found["orphans"]
            assert not orphan["counted"] and not found["interrupted"]
            journal=area/"recovered.jsonl"
            journal.write_bytes(p.orjson.dumps(dict(orphan,recovered=True))+b"\n")
            assert scan(area,{(0,2):frozen},[journal])["committed"]==1
        else:
            assert len(found["interrupted"])==1 and not found["orphans"]
        cases.append(dict(test=name,result="detected",recovery=found))
    corrupt=directory/"truncated.json.gz"
    corrupt.write_bytes(raw[:-9])
    cases.append(deny("truncated gzip",lambda:verify_file(corrupt)))
    corrupt=directory/"wrong-digest.json.gz"
    corrupt.write_bytes(gzip.compress(p.orjson.dumps(dict(item,digest="0"*64)),mtime=0))
    cases.append(deny("wrong digest",lambda:verify_file(corrupt)))
    assert publish_verified(source,raw,digest)[1] is False
    cases.append(dict(test="identical existing evidence",result="deduplicated without replacing evidence"))
    cases.append(deny("conflicting existing semantic identity",lambda:publish_verified(source,raw,"0"*64)))
    wrong=gzip.compress(p.orjson.dumps(dict(item,proof=dict(item["proof"],seed=item["proof"]["seed"]+1))),mtime=0)
    cases.append(deny("same digest with foreign case identity",lambda:publish_verified(source,wrong,digest)))
    wrong_area=directory/"foreign-orphan"
    wrong_area.mkdir()
    (wrong_area/"p00-00003.json.gz").write_bytes(wrong)
    cases.append(deny("orphan with a foreign seed and unchanged semantic digest",lambda:scan(wrong_area,{(0,3):frozen},[])))

    ready,release=Event(),Event()
    output=directory/"queue"
    output.mkdir()
    raw_json=gzip.decompress(raw)
    def hold(path,body,fingerprint):
        ready.set()
        assert release.wait(15)
        return publish_verified(path,body,fingerprint)
    with (output/"lane-00.jsonl").open("wb",buffering=0) as ledger:
        writer=Publisher(ledger,p.orjson.dumps,hold,1)
        writer.submit(dict(id=0,phase=0,digest=digest,stages={},host_cpu_cycles=[0,None]),output/"p00-00000.json.gz",raw_json)
        assert ready.wait(15)
        assert writer.stats["committed"]==0 and ledger.tell()==0
        def admission():
            writer.submit(dict(id=1,phase=0,digest=digest,stages={},host_cpu_cycles=[0,None]),output/"p00-00001.json.gz",raw_json)
        background=Thread(target=admission)
        background.start()
        deadline=perf_counter()+5
        from time import sleep
        while writer.stats["backpressure"]==0 and perf_counter()<deadline:
            sleep(.005)
        try:
            assert writer.stats["backpressure"]==1 and background.is_alive() and ledger.tell()==0
        finally:
            release.set()
            background.join(15)
            writer.close()
        assert writer.stats["peak_depth"]==1 and writer.stats["committed"]==2
    assert scan(output,{(0,0):frozen,(0,1):frozen},[output/"lane-00.jsonl"])["committed"]==2
    cases.append(dict(test="bounded backpressure and visibility after atomic evidence",result="passed",stats=writer.stats))

    def failed_write(*_):
        raise OSError("injected publisher failure")
    with (directory/"failed-writer.jsonl").open("wb",buffering=0) as ledger:
        writer=Publisher(ledger,p.orjson.dumps,failed_write,2)
        writer.submit(dict(id=9,phase=0,digest=digest,stages={},host_cpu_cycles=[0,None]),directory/"never.json.gz",raw_json)
        cases.append(deny("writer exception before publication",writer.close))
        assert ledger.tell()==0 and writer.stats["committed"]==0

    area=directory/"short-journal"
    area.mkdir()
    receipt=area/"lane-00.jsonl"
    attempting,proceed=Event(),Event()
    with receipt.open("xb",buffering=0) as stream:
        class ShortJournal:
            def write(self, line):
                attempting.set()
                assert proceed.wait(15)
                return stream.write(line[:len(line)//2])
        writer=Publisher(ShortJournal(),p.orjson.dumps,publish_verified,2)
        first=area/"p00-00010.json.gz"
        later=area/"p00-00011.json.gz"
        try:
            writer.submit(dict(id=10,phase=0,digest=digest,stages={},host_cpu_cycles=[0,None]),first,raw_json)
            assert attempting.wait(15)
            writer.submit(dict(id=11,phase=0,digest=digest,stages={},host_cpu_cycles=[0,None]),later,raw_json)
        finally:
            proceed.set()
        cases.append(deny("short receipt poisons the lane before the next publication",writer.close))
        assert writer.stats["committed"]==0 and first.exists() and not later.exists()
    found=scan(area,{(0,10):frozen,(0,11):frozen},[receipt])
    assert found["committed"]==0 and len(found["orphans"])==1
    save(directory/"results.json",dict(cases=cases))
    print("passed",len(cases),"recovery cases",flush=True)


if __name__=="__main__":
    if sys.argv[1:2]==["--crash"]:
        crash(sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]).read_bytes())
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("name")
    args=parser.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    fixtures(ROOT/args.name)
