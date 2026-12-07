"""Read-only IL witnesses from the installed v0.114.0 assembly via the official host."""
import os
import subprocess
from time import time_ns

from ceiling0_sn import CLR9
from ceiling02_paths import OUT, RAW, artifact, checked, pin, save


def run():
    host = RAW / "official-host"
    app = checked(artifact("build-official.json")["binary"])[0]
    folder = RAW / "rule-il" / str(time_ns())
    folder.mkdir(parents=True)
    probes = (("PlatingPower", "AfterSideTurnStart"), ("CombatManager", "StartTurn"),
              ("SurprisePower", "AfterDeath"), ("InfestedPower", "AfterDeath"),
              ("SunkenStatue", "DiveIntoWater"), ("PotionReward", "OnSelect"))
    results = []
    for kind, method in probes:
        log = folder / f"{kind}-{method}.log"
        with log.open("wb") as stream:
            proc = subprocess.run([CLR9, app, "fidelity", "--scan-il", "--type", kind, "--method", method,
                                   "--game-dir", host / "game"], cwd=host, stdout=stream, stderr=subprocess.STDOUT,
                                  env=dict(os.environ, DOTNET_PROCESSOR_COUNT="1"),
                                  creationflags=subprocess.CREATE_NO_WINDOW, timeout=45)
        raw = log.read_text(encoding="utf8", errors="replace")
        results.append({"type": kind, "method": method, "exit": proc.returncode,
                        "decoded": "== " in raw, "receipt": pin(log)})
    save(OUT / "native-il.json", {"game": artifact("build-official.json")["game"], "records": results})


if __name__ == "__main__":
    run()
