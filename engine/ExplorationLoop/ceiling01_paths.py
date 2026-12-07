"""Isolated CEILING-0.1 evidence and inherited frozen panel."""
from ceiling0_paths import ASSET, DEPS, HERE, OUT as CEILING0, REPO, checked, digest, pin, read, save

OUT = REPO / "experiments/m1-rep-16-ceiling-0.1"
RAW = ASSET / "experiment-logs/rep16-ceiling-0.1"
CLOCK = read(OUT / "clock.json")
