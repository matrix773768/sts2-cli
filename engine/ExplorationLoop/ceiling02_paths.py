"""Separate CEILING-0.2 identity and frozen dependencies."""
import os
import re

from ceiling01_paths import ASSET, CEILING0, DEPS, HERE, OUT as CEILING01, REPO, checked, digest, pin, read, save

OUT = REPO / "experiments/m1-rep-16-ceiling-0.2"
RAW = ASSET / "experiment-logs/rep16-ceiling-0.2"
PREVIOUS, PREVIOUS_RAW = OUT, RAW
CEILING2 = os.environ.get("CEILING2_RUN") == "1"
CEILING1 = CEILING2 or os.environ.get("CEILING1_RUN") == "1"
HARD_AUDIT = CEILING1 or os.environ.get("CEILING03_RUN") == "1"
PLATING_RETIMED = HARD_AUDIT and os.environ.get("CEILING03_PLATING") == "1"
if HARD_AUDIT:
    OUT = OUT.with_name("m1-rep-16-ceiling-0.3")
    RAW = RAW.with_name("rep16-ceiling-0.3")
CEILING03, CEILING03_RAW = OUT, RAW
if CEILING1:
    OUT = OUT.with_name("m1-rep-16-ceiling-1")
    RAW = RAW.with_name("rep16-ceiling-1")
CEILING1_OUT = OUT
if CEILING2:
    OUT = OUT.with_name("m1-rep-16-ceiling-2")
    RAW = RAW.with_name("rep16-ceiling-2")
WORKSPACE_REPRO = os.environ.get("CEILING02_REPRO")
if WORKSPACE_REPRO is not None:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,31}", WORKSPACE_REPRO):
        raise ValueError("Invalid CEILING02_REPRO identifier")
    OUT = OUT.parent / f"{OUT.name}-repro-{WORKSPACE_REPRO}"
    RAW = RAW.parent / f"{RAW.name}-repro-{WORKSPACE_REPRO}"
P5C = REPO / "experiments/m1-rep-15-portfolio-5c"
CLOCK = read(OUT / "clock.json")
SEED_PREFIX = "C2A"


def artifact_path(file):
    folders = ((OUT, CEILING1_OUT, CEILING03, PREVIOUS) if CEILING2 else
               (OUT, CEILING03, PREVIOUS) if CEILING1 else (OUT, PREVIOUS))
    return next((folder / file for folder in folders if (folder / file).is_file()), PREVIOUS / file)


def artifact(file):
    return read(artifact_path(file))
