"""REP-12E identity, isolated output paths, and absolute deadlines."""

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / "JointTurn"))
from common import ASSET, REPO, bindings, read, sha, write

BASE = "bf410c644dd5741e94314e2917970b5c650fb8d6"
REPRODUCTION = os.environ.get('REP12E_REPRO_ID')
if REPRODUCTION:
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,31}',REPRODUCTION):
        raise ValueError('Invalid REP12E_REPRO_ID')
    start = datetime.fromisoformat(os.environ['REP12E_REPRO_START'])
    if start.tzinfo is None:
        raise ValueError('REP12E_REPRO_START needs an explicit timezone offset')
    START = start.timestamp()
else:
    START = datetime(2026, 12, 4, 17, 2, 32, tzinfo=timezone(timedelta(hours=8))).timestamp()
END = START + 120 * 60
RESERVE = END - 20 * 60
edition = 'rep12e-repro-'+REPRODUCTION if REPRODUCTION else 'rep12e-v1'
OUT = REPO / 'experiments' / ('m1-rep-12e-repro-'+REPRODUCTION if REPRODUCTION else 'm1-rep-12e')
RAW = ASSET / 'experiment-logs' / edition
BUILD = ASSET / 'engine-builds' / edition
EXE = BUILD / "target/release/rep12e.exe"
PREV = REPO / "experiments/m1-rep-12d"
PREV_RAW = ASSET / "experiment-logs/rep12d-v1"
PREV_BUILD = ASSET / "engine-builds/rep12d-v1"

SPLITS = {"gate": (4292000000, 24), "supplement": (4292100000, 96)}
FORBIDDEN = (4291401024, 4291404095)


def check_worlds(jobs):
    assert all(not FORBIDDEN[0] <= job["seed"] <= FORBIDDEN[1] for job in jobs)


def freeze():
    previous = read(PREV / "protocol.json")
    actor = previous["policy"]["checkpoint"]
    inputs = {"actor": actor, "value": previous["frozen"]["old_value"],
              "greedy": previous["frozen"]["greedy"], "open": previous["frozen"]["open_search"],
              "combat": previous["frozen"]["U5313"], "card_rewards": previous["frozen"]["BXL32000"],
              "outside": previous["frozen"]["REP5"], "outside_metadata": previous["frozen"]["REP5_metadata"],
              "k_actor": previous["frozen"]["K1"]["actor"], "k_engine": previous["frozen"]["K1"]["binary"],
              "previous_planner": previous["main_exe"], "proof_engine": previous["frozen"]["training_teacher"]}
    for item in inputs.values():
        assert sha(ASSET / item["path"]) == item["sha256"], item["path"]
    policy = dict(base=BASE, start=START, deadline=END, archive_reserve=RESERVE, frozen=inputs,
                  previous_seal=sha(PREV / "formal-seal.json"), previous_pause=sha(PREV / "diagnostic-pause-index.json.gz"),
                  splits=SPLITS, reserved_12d_worlds=FORBIDDEN, game=previous["game_version"],
                  physical_caps=[24, 40, 64], actor_forwards_per_query=1, logical_cap_multiplier=7,
                  generated_cap_multiplier=4, attempted_cap_multiplier=1,
                  reference="U5313 from the sanitized query root; at most min(18, floor(cap/2)) physical steps",
                  deployment="Reference and at least two certified routes; otherwise real U5313 fallback. No proactive reveal or unpriced commitment.",
                  context="Slot-prefix completion of frozen J; pooled frozen target keys, actual prior assignments and native feasibility. Both arms score once per query.")
    path = OUT / "protocol.json"
    if path.exists():
        import json
        assert read(path) == json.loads(json.dumps(policy))
    else:
        write(path, policy)
    return policy
