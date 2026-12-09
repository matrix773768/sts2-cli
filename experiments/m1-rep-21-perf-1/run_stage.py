"""Dispatch supervised PERF-1 stages."""
import os
from pathlib import Path
import sys

from bench import verify_inputs


def main():
    manifest = verify_inputs()
    stage,*args = sys.argv[1:]
    output = Path(os.environ["PERF21_STAGE"])
    if stage.startswith("native-"):
        from native_build import build
        build(stage.removeprefix("native-"),output)
    elif stage == "negative":
        from native_bench import negative
        negative(output,*args)
    elif stage == "trial":
        from native_bench import trial
        trial(manifest,*args)
    elif stage == "relabel":
        from public_inventory import run
        run(output,manifest,*args)


if __name__ == "__main__":
    main()
