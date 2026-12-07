"""Import already opened game objects into HotKernel in a distinct, model-free process."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
from time import perf_counter, time_ns

from ceiling0_sn import CLR9, FLAGS
from ceiling01_capture import dependencies
from ceiling01_paths import CEILING0, OUT, RAW, REPO, checked, pin, read, save


def pinned_solver():
    build = read(REPO.parent / "sts2-cli/logs/hk1a-final-build/build.json")
    assembly = Path(build["dll"])
    conf = read(assembly.with_suffix(".runtimeconfig.json"))["runtimeOptions"]["configProperties"]
    configured = Path(conf["CombatSolverDll"]).resolve()
    root = RAW / "cs-live-runtime"
    root.mkdir(exist_ok=True)
    dll = root / configured.name
    shutil.copyfile(configured, dll)
    solver = pin(dll)
    assert solver["sha256"] == next(h for name, h in build["artifacts"].items()
                                    if Path(name).resolve() == configured)
    compat = Path(conf["RitsuLibCompatDir"]).with_name("0.114.0")
    shared = Path(conf["RitsuLibSharedDir"])
    libraries = []
    for path in (compat, shared):
        dest = root / path.name
        dest.mkdir(exist_ok=True)
        for dll_file in sorted(path.glob("STS2-RitsuLib*.dll")):
            target = dest / dll_file.name
            shutil.copyfile(dll_file, target)
            libraries.append(pin(target))
    assert libraries, "Matching control RitsuLib not installed"
    return dll, [root / compat.name, root / shared.name], solver, libraries


def control(case, base, folder, solver, libraries):
    from spire.host import HostConfig, HostProcess
    from spire.schema import G, H, WORD, ResetFlag, Table
    root = RAW / "hosts/oracle-1140"
    tape = read(checked(case["physical"])[0])
    rows = tape["first"]["rows"]
    public = [bytes.fromhex(payload) for payload in tape["frames"]]
    # This process replays an archived tape and never runs a learned policy.
    private = folder / "native.private.jsonl"
    proof = folder / "import.oracle-private.json"
    env = dict(os.environ, CEILING01_HOST_PRIVATE=str(private), CEILING01_ORACLE_SOLVER=str(solver),
               CEILING01_ORACLE_RECEIPT=str(proof), CEILING01_ORACLE_LIBRARIES=os.pathsep.join(map(str, libraries)),
               DOTNET_PROCESSOR_COUNT="1")
    if "CEILING01_HOST_SEED" in env:
        raise ValueError("Use the archived ordinary RESET for this independent control")
    cfg = HostConfig(command=tuple(map(str, [CLR9, base, "--serve", "--game-dir", root / "game",
                    "--vocab-dir", root / "vocab", "--max-decisions", 180, "--turn-cap", 35])),
                     cwd=str(root), env=env, name="oracle-private", start_timeout=45, reset_timeout=45,
                     max_restarts=0, log_path=str(folder / "native.stderr.log"))
    character = read(root / "vocab/vocab.json")["categories"]["character"]["entries"].index("IRONCLAD")
    cut = int(H.HOST_US) * WORD
    started = perf_counter()
    prefix = []
    error = None
    try:
        with HostProcess(cfg) as host:
            frame = host.reset(case["seed"], [character], 10, flags=FLAGS)
            for i, item in enumerate(rows):
                payload = bytes(frame.payload)
                assert frame.hdraw is None and not FLAGS & int(ResetFlag.HIDDEN)
                assert payload[:cut] + payload[cut + WORD:] == public[i][:cut] + public[i][cut + WORD:]
                if frame.gvals[G.IN_COMBAT]:
                    break
                binding = frame.table(Table.ACTIONS)[item["row"]].tolist()
                assert binding == item["binding"]
                prefix.append({"decision": i, "row": item["row"], "binding": binding})
                frame = host.step(item["row"])
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc)[:240]}
    capture = read(proof) if proof.is_file() else None
    result = {"seed": case["seed"], "official_control": case["physical"], "applied_prefix": prefix,
              "root_captured": capture is not None, "wall_s": perf_counter() - started, "host_error": error,
              "import": capture, "files": [pin(path) for path in (private, proof, folder / "native.stderr.log")
                                            if path.is_file()]}
    save(folder / "result.json", result)
    return result


def run():
    dependencies()
    exe = checked(read(OUT / "host-oracle-1140.json")["host"])[0]
    solver, libs, solver_ref, library_refs = pinned_solver()
    cases = read(CEILING0 / "sn-play-advisor9.json")["records"]
    assert len(cases) == 3 and all(case["verified"] for case in cases)
    parent = RAW / "cs-live-control" / str(time_ns())
    parent.mkdir(parents=True)
    started = perf_counter()

    def one(item):
        i, case = item
        folder = parent / str(i)
        folder.mkdir()
        return control(case, exe, folder, solver, libs)

    with ThreadPoolExecutor(3) as pool:
        records = list(pool.map(one, enumerate(cases)))
    save(OUT / "cs-live-control.json", {"scope": "already opened .NET v0.114.0 controls only",
         "historical_target_roots": 0, "model_process": False, "solve_calls": 0,
         "solver": solver_ref, "libraries": library_refs, "records": records,
         "wall_s": perf_counter() - started})
    print("Live object imports", [r["import"]["status"] if r["import"] else "no_import" for r in records], flush=True)


if __name__ == "__main__":
    run()
