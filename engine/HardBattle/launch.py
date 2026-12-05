"""Place each Hard study phase and its descendants inside the FAST-1 Windows Job."""
import os
import sys

from hard_paths import HERE, OUT, RAW
import guard

STAGES = {"panel", "battle", "inventory", "diagnose", "report", "speed", "parity"}
assert sys.argv[1] in STAGES
os.environ["FAST1_RUN"] = "first"
guard.HERE = HERE
guard.OUT = OUT
guard.RAW = RAW
raise SystemExit(guard.supervise(sys.argv[1], sys.argv[2:]))
