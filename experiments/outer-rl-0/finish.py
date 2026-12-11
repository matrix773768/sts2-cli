"""Run the independently scoped extension, reduce results and close telemetry."""
from argparse import ArgumentParser
from datetime import datetime
from time import sleep, time
from campaign import JOB, read, run
from rl_lock import exclusive


def main(wait_for_core):
    deadline=datetime.fromisoformat(read(JOB/"start.json")["deadline"]).timestamp()
    done=JOB/"panels/sample-G/result.json"
    while wait_for_core and not done.exists() and time()<deadline-600:
        sleep(20)
    if not done.exists():
        raise RuntimeError("Core sampled confirmation pending; no extension or seal")
    run("extension.py")
    if (JOB/"panels/extra-route/result.json").is_file():
        run("route_readout.py")
    run("results.py")
    (JOB/"reader.done").touch(exist_ok=True)
    (JOB/"monitor.done").touch(exist_ok=True)
    # The monitor appends one line per completed scan and checks the marker each second.
    sleep(3)
    run("seal.py")


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--wait-for-core",action="store_true")
    with exclusive("postrun"):
        main(parser.parse_args().wait_for_core)
