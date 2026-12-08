"""Independent run directories and the shared research deadline."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("ChanceConfirm")))
from paths21 import ASSET, OUT as CHANCE21, REPO, open_pin, pin, read, save, sha

ROUTE = REPO / "experiments/m1-rep-18-chance-2.2"
BOOT = REPO / "experiments/m1-rep-19-bootstrap-0"
RAW_ROUTE = ASSET / "experiment-logs/rep18-chance-2.2/first"
RAW_BOOT = ASSET / "experiment-logs/rep19-bootstrap-0/first"
BUILD = ASSET / "engine-builds/rep18-chance-2.2"
CLOCK = read(ROUTE / "clock.json")
DOMAINS = {"engineering": (4022000000, 16), "act": (4022010000, 4096),
           "diagnosis": (4022020000, 512), "production": (4022030000, 1024),
           "direct": (4022040000, 1024), "direct-nb": (4022050000, 1024)}
ROUTES = ("B2", "B2-NB", "B2-NBC")
ORDINARY = {"Normal", "Weak", "Ordinary"}


def cutoff(role):
    return datetime.fromisoformat(CLOCK[role]).timestamp()


def configure(raw):
    import chance_runtime
    chance_runtime.RAW = raw
    chance_runtime.configure()


def isolation():
    prior = read(CHANCE21 / "source-isolation.json")
    exclude = {**prior["excluded"], **{"21-" + k: v for k, v in prior["new"].items()}}
    for role, (seed, count) in DOMAINS.items():
        for other, (start, size) in {**exclude, **DOMAINS}.items():
            if role != other:
                assert seed + count <= start or start + size <= seed, (role, other)
    return dict(new=DOMAINS, excluded=exclude, basis=sha(CHANCE21 / "source-isolation.json"))
