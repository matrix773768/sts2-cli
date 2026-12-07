"""Revalidate receipts, close admission, and index evidence without private wire mixing."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import re

from ceiling01_paths import CEILING0, CLOCK, OUT, RAW, REPO, checked, pin, read, save

MANIFEST = "5756684179086186957"
BUILD = "26625880"


def local_file(path):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return {"path": str(path), "sha256": h.hexdigest(), "bytes": path.stat().st_size}


def environment():
    steam = Path.home() / "Desktop/STEAM"
    current = steam / "steamapps/common/Slay the Spire 2"
    cached = steam / "steamapps/content/app_2868840/depot_2868841"
    log = steam / "logs/content_log.txt"
    receipt = []
    if log.is_file():
        for line in log.read_text(encoding="utf8", errors="replace").splitlines():
            # Preserve only the exact status and time. Manifest URL and auth data are outside this receipt.
            if MANIFEST in line and ("Failed to get manifest request code, 'Access Denied'" in line
                                     or f"finished update, 1 mounted depots (BuildID {BUILD})" in line):
                receipt.append({"local_time": line[:21].strip("[] "), "status": (
                    "historic_local_install" if "finished update" in line else "manifest_request_denied")})
    mounted = current / "release_info.json"
    fresh = cached / "release_info.json"
    assets = []
    for name, path in (
        ("current_game", current / "data_sts2_windows_x86_64/sts2.dll"),
        ("current_pack", current / "SlayTheSpire2.pck"),
        ("prior_adjacent_managed", REPO.parent / "sts2-cli/lib/sts2.dll"),
        ("clr9", REPO.parent / "sts2-cli/logs/m0-v5/dotnet9/dotnet.exe"),
    ):
        if path.is_file():
            assets.append({"name": name, **local_file(path)})
    appmanifest = steam / "steamapps/appmanifest_2868840.acf"
    appinfo = appmanifest.read_text(encoding="utf8", errors="replace")
    installed = re.search(r'"buildid"\s+"(\d+)"', appinfo)
    result = {"target": "v0.113.0", "app": "2868840", "windows_depot": "2868841",
              "windows_manifest": MANIFEST, "build": BUILD, "steam_receipts": receipt,
              "installed_build": installed[1] if installed else None,
              "mounted_release": read(mounted) if mounted.is_file() else None,
              "isolated_depot_release_present": fresh.is_file(), "local_assets": assets,
              "public_sources": ["https://steamdb.info/patchnotes/26625880/",
                                 "https://steampeaks.com/patchnotes/26625880",
                                 "https://steamdb.info/app/2868840/depots/"]}
    save(OUT / "environment.json", result)
    return result


def references(obj):
    if isinstance(obj, dict):
        if {"path", "sha256", "bytes"} <= obj.keys():
            yield obj
        else:
            for value in obj.values():
                yield from references(value)
    if isinstance(obj, list):
        for value in obj:
            yield from references(value)


def run():
    env = environment()
    assert env["target"] == "v0.113.0"
    assert not env["isolated_depot_release_present"]
    assert any(x["status"] == "manifest_request_denied" for x in env["steam_receipts"])
    source = read(CEILING0 / "source.json")
    roster = read(checked(source["roster"])[0])
    rust = read(OUT / "rust-prefix.json")
    control = read(OUT / "control-prefix-diff.json")
    assert len(roster) == len(control["rows"]) == len(rust["index"]) == 24
    entries = []
    for ordinal, (case, proof, result) in enumerate(zip(roster, rust["index"], control["rows"], strict=True)):
        assert case["id"] == result["id"] and case["enc"] == proof["encounter"] == result["encounter"]
        assert ordinal == proof["ordinal"] == result["ordinal"]
        entries.append({"id": case["id"], "ordinal": ordinal, "encounter": case["enc"],
                        "rust_physical_recovery": "independent_cold_match",
                        "dotnet_v01130_recovery": "runtime_assets_unavailable",
                        "spire_net": "not_run_no_admissible_root",
                        "combat_solver": "not_run_no_admissible_root",
                        "other_version_prefix": result["status"], "other_version_prefix_step": result.get("decision_index"),
                        "rust_root": proof["root"], "rust_physical": proof["physical"]})
    save(OUT / "admission.json", {"roster": source["roster"], "roots": entries,
         "matched_v01130_dotnet": 0, "spire_net_admitted": False, "combat_solver_admitted": False,
         "target_oracle_searches": 0, "target_terminal_confirmations": 0})
    included = {
        "rust-build.json", "rust-prefix.json", "control-prefix-diff.json", "host-abi-1131.json",
        "host-control-1140.json", "host-root-capture-1140.json", "host-oracle-1140.json",
        "sn-public-control.json", "cs-live-control.json", "hk-native-potion.json", "admission.json",
    }
    refs = {}
    for name in included:
        for ref in references(read(OUT / name)):
            key = ref["path"]
            if key in refs:
                assert refs[key]["sha256"] == ref["sha256"], key
            refs[key] = ref
    historical = [source["roster"], read(CEILING0 / "boss-loss-roots.json")["index"],
                  read(CEILING0 / "roots.json")["oracle_private"], read(CEILING0 / "roots.json")["public"]]
    for ref in historical:
        refs[ref["path"]] = ref
    for mode in ("control-1140", "root-capture-1140", "oracle-1140"):
        host = checked(read(OUT / f"host-{mode}.json")["host"])[0]
        observer = pin(host.with_name("SpireHost.Obs.dll"))
        refs[observer["path"]] = observer
    receipts = {path.name: read(path) for path in sorted((OUT / "jobs").glob("*.json"))}
    assert receipts and all(r["active_after"] == 0 for r in receipts.values())
    for r in receipts.values():
        asset = pin(RAW / r["log"])
        refs[asset["path"]] = asset
    for ref in refs.values():
        checked(ref)
    end = datetime.now().astimezone()
    start = datetime.fromisoformat(CLOCK["start"])
    save(OUT / "archive.json", {"closed": end.isoformat(), "elapsed_s_to_archive": (end - start).total_seconds(),
         "asset_refs_checked": len(refs), "refs": [refs[k] for k in sorted(refs)],
         "jobs": len(receipts), "job_exits": Counter(str(r["exit"]) for r in receipts.values()),
         "jobs_forced": sum(r["forced"] for r in receipts.values()),
         "windows_job_processes_remaining": sum(r["active_after"] for r in receipts.values()),
         "reference_index": sorted(included), "private_paths_only_for_restore_or_oracle": True})
    print(f"Archived {len(entries)} roots, {len(refs)} verified references, {len(receipts)} drained Windows Jobs.")


if __name__ == "__main__":
    run()
