"""Reproduce and localize a raw collector assertion. Never use its projected state."""
from cradle import *
from rp_run import *


def diagnose(tag,source):
    src=JOB/"failures"/source
    prev=read(src)
    root=JOB/"diagnose"/tag
    lab=ReplayLab(VERSION,root/"runtime")
    first=lab.cpu()
    try:
        seen=[]
        for attempt in range(2):
            calls=[]
            def follow(req):
                a=prev["requests"][len(calls)]
                assert a["request"]==sig(req)
                calls.append(req)
                return a["choice"],a
            try:
                lab.play(prev["seed"],follow,prev["options"].get("audit_force",[]),prev["options"]["rp_oracle"])
            except RuntimeError:
                assert lab.bridge.proc.poll() is not None
                message=(lab.bridge.work/"stderr").read_text(errors="replace")
                assert len(calls)==len(prev["requests"]) and message[-1600:] in prev["error"]
                print(message[:220],calls[-1]["decision"]["candidates"][prev["requests"][-1]["choice"]]["action"],flush=True)
                seen.append(dict(message=message,calls=calls))
                lab.replace_collector()
            else:
                raise AssertionError("nonreproducible interrupt")
        assert seen[0]["calls"]==seen[1]["calls"]
        print(put(root/"record.json.gz",dict(source=pin(src),seen=seen,cpu=lab.cpu()-first)))
    finally:
        lab.close()


if __name__=="__main__":
    diagnose(*sys.argv[1:])
