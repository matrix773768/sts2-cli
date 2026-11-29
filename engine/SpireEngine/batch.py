"""Low-frequency bindings. One native process handles a whole cohort; JSON is for export."""
import json
from pathlib import Path
import subprocess


def produce(executable, output, seeds):
    seeds = list(seeds)
    if not seeds:
        raise ValueError("Supply at least one seed")
    result = subprocess.run([str(Path(executable).resolve()), "run", str(output),
                             *map(str, seeds)], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def experiences(path):
    with Path(path).open(encoding="utf8") as source:
        header = json.loads(next(source))
        if header.get("wire") != "public-experience/1":
            raise ValueError("Unknown experience protocol")
        for line in source:
            yield json.loads(line)
