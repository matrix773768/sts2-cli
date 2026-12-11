"""Continuously reduce sealed panels; never open a partially published cohort."""
from datetime import datetime
from time import sleep, time
from analyze import extract
from rl_backend import JOB, read


def main():
    end=datetime.fromisoformat(read(JOB/"start.json")["deadline"]).timestamp()
    finished=set()
    while time()<end and not (JOB/"reader.done").exists():
        ready=sorted((JOB/"panels").glob("*/result.json"))
        selected=[p.parent.name for p in ready if p.parent.name.startswith(("train-","dev-","confirm-","sample-","extra-"))]
        for name in selected:
            if name not in finished:
                extract(name)
                finished.add(name)
        if "sample-G" in finished:
            return
        sleep(15)


if __name__=="__main__":
    main()
