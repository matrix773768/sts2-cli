"""Read historical receipts and cross-check the independent short-proof implementations."""
from collections import Counter, defaultdict
import ctypes as ct
import os
import platform
import shutil
import subprocess
import sys
from time import perf_counter
import winreg

import torch

from worker import ASSET, OP, OUTPUT, REPO, VARIANTS, identity, open_pin, read, save, sha, signatures


def machine():
    sys.path.insert(0,str(REPO / "tools"))
    from training_manager.windows import Memory, resources
    memory = Memory()
    memory.length = ct.sizeof(memory)
    kernel = ct.windll.kernel32
    assert kernel.GlobalMemoryStatusEx(ct.byref(memory))
    length = ct.c_uint32()
    kernel.GetLogicalProcessorInformationEx(0,None,ct.byref(length))
    buffer = ct.create_string_buffer(length.value)
    assert kernel.GetLogicalProcessorInformationEx(0,buffer,ct.byref(length))
    offset = 0
    efficiency = Counter()
    while offset < length.value:
        size = ct.c_uint32.from_buffer(buffer,offset+4).value
        assert size >= 8
        efficiency[buffer[offset+9].hex()] += 1
        offset += size
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        cpu = winreg.QueryValueEx(key,"ProcessorNameString")[0]
    storage_ids = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Enum\SCSI") as key:
        for index in range(winreg.QueryInfoKey(key)[0]):
            storage_ids.append(winreg.EnumKey(key,index))

    def command(*args):
        try:
            return subprocess.check_output(args,encoding="utf8",errors="replace",timeout=15).splitlines()
        except (OSError,subprocess.SubprocessError) as error:
            return [str(error)]

    compiler = ASSET / "engine-builds/rep18-chance-2.2/target/.rustc_info.json"
    compiler_lines = [o["stdout"] for o in read(compiler)["outputs"].values() if o["stdout"].startswith("rustc ")]
    return dict(cpu=cpu,cores=sum(efficiency.values()),efficiency_classes=efficiency,logical=os.cpu_count(),
                windows=platform.platform(),ram_bytes=memory.total,disk=shutil.disk_usage(REPO)._asdict(),
                storage_ids=storage_ids,
                python=platform.python_version(),torch=torch.__version__,cuda=torch.version.cuda,
                dotnet=command("dotnet","--list-runtimes"),rust_build=compiler_lines,rust_build_receipt=sha(compiler),
                gpu=command("nvidia-smi","--query-gpu=name,memory.total,driver_version","--format=csv"),
                snapshot=resources(REPO,gpu=True),torch_threads=torch.get_num_threads())


def proofs(manifest, count):
    from native22 import digest, fight_job, make_root, p, proof_job
    from paths22 import ROUTE, configure
    from chance_runtime import Proof
    configure(OUTPUT)
    build = read(ROUTE / "cached-proof-build.json")
    names = ("prior", "binary")
    engines = {k:Proof(open_pin(build[k]),False) for k in names}
    rows = []
    source = None
    active = None
    try:
        for index,row in enumerate(manifest["run"][:count]):
            if active != row["source"]:
                active = row["source"]
                source = read(open_pin(active))
            record = next(r["arms"]["Official"] for r in source if r["seed"] == row["seed"])
            seed = row["seed"]
            world = record["world"]
            result = record["result"]
            entries = {e[0]:dict(floor=e[1],enc=e[2],room=e[3],boss=e[4]) for e in result["proof"]["entries"]}
            native = defaultdict(Counter)
            for kind in ("b", "c"):
                stages = Counter()
                payload = []
                archived = []
                keys = Counter()
                prefixes = Counter()
                for quote in result[kind+"_receipts"]:
                    tick = perf_counter()
                    prefix = world["tape"][:quote["step"]]
                    root = make_root(fight_job(seed,prefix,entries[quote["entry"]]),prefix)
                    stages["restore_roots"] += 1
                    if kind == "c":
                        stages["candidate_actions"] += len(quote["candidates"])
                    sample_keys = {s["key"] for s in quote["samples"]}
                    stages["distinct_root_conditions"] += len(sample_keys)
                    stages["repeated_root_condition_keys"] += len(quote["samples"])-len(sample_keys)
                    for sample in quote["samples"]:
                        native[kind].update(sample["native_profile"])
                        proof = proof_job(root,sample)
                        stages["samples"] += 1
                        stages["physical"] += sample["physical"]
                        stages["search"] += sample["search"]
                        if proof is not None:
                            payload.append(proof)
                            archived.append(sample["proof"]["sha256"])
                            keys[identity(p.orjson.loads(p.orjson.dumps(proof)))] += 1
                            prefixes[quote["step"]] += 1
                    stages["requests_s"] += perf_counter()-tick
                stages["complete_duplicate_jobs"] = len(payload)-len(keys)
                stages["repeat_restore_roots"] = len(payload)-len(prefixes)
                outputs = {}
                clocks = {}
                order = names if (index + (kind == "c")) % 2 == 0 else names[::-1]
                for name in order:
                    tick = perf_counter()
                    outputs[name] = engines[name].check(payload)
                    clocks[name] = perf_counter()-tick
                assert outputs["prior"] == outputs["binary"],(seed,kind)
                assert [digest(q) for q in outputs["binary"]] == archived,(seed,kind)
                rows.append(dict(seed=seed,kind=kind,cold=index==0,seconds=clocks,counts=stages,
                    input_bytes=len(p.orjson.dumps(payload)), output_bytes=len(p.orjson.dumps(outputs["binary"])),native=native[kind]))
    finally:
        for engine in engines.values():
            engine.close()
    return dict(exact=True,rows=rows,pins={k:build[k] for k in names})


def official_identity(route):
    import official20
    official20.RAW = OUTPUT / "official"
    lab = official20.Official()
    rows = []
    incoming = Counter()
    base_run = lab.bridge.run

    def counted_run(job,score,outer,clocks):
        def count_score(query):
            incoming["o96_C_menu"] += 1
            return score(query)

        def count_other(query):
            kind = next((k for k in ("chance_key_request","first_offer","first_quotes") if k in query),"outside")
            incoming[kind] += 1
            return outer(query)

        return base_run(job,count_score,count_other,clocks)

    lab.bridge.run = counted_run
    try:
        for record in read(route / "engineering.json")["rows"][:4]:
            incoming.clear()
            old = read(open_pin(record["file"]))["arms"]["B2-NBC"]
            _, new = lab.actual(record["seed"],trace=True)
            fields = ("tape","terminal_inventory","run_end","recorded_queries","b_receipts","c_receipts")
            assert new["verified"] and signatures(new,fields) == signatures(old,fields), record["seed"]
            rows.append(dict(seed=record["seed"],verified=True,seconds=new["wall_s"],search_steps=new["search_steps"],
                actual_roots=new["queries"],requests=dict(incoming),host=new["host"]))
    finally:
        lab.close()
    return rows


def archive_io(manifest):
    from bs_paths import pin

    refs = {"run":manifest["run"][0]["source"],"build":manifest["build"][0]["source"]}
    rows = {}
    for panel,ref in refs.items():
        path = OUTPUT / f"{panel}-evidence-sample.json.gz"
        tick = perf_counter()
        data = read(open_pin(ref))
        load_s = perf_counter()-tick
        if panel == "run":
            variants = {name for name,_,_ in VARIANTS}
            data = [r | {"arms":{k:v for k,v in r["arms"].items() if k in variants}} for r in data]
        tick = perf_counter()
        save(path,data)
        write_s = perf_counter()-tick
        tick = perf_counter()
        fingerprint = pin(path)
        hash_s = perf_counter()-tick
        assert read(path) == data
        rows[panel] = dict(rows=len(data),input=ref,artifact=fingerprint,load_s=load_s,write_s=write_s,hash_s=hash_s)
    return rows


def audit(manifest, limit=12):
    route = REPO / "experiments/m1-rep-18-chance-2.2"
    historical = {p:dict(sha256=sha(route/p),data=read(route/p)) for p in
                  ("act-profile.json", "host-profile.json", "cached-proof-acceptance.json")}
    save(OUTPUT / "environment.json",machine())
    save(OUTPUT / "result.json",dict(panel="audit",previous=historical,proof=proofs(manifest,limit),
                                   official=official_identity(route),archive_io=archive_io(manifest)))
