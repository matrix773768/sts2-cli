"""Independently recreate the native planning rejection. Never substitute an action."""
from rp_lab import *
from rp_run import put


def signature(text):
    # Only consider known collector stop sites, never Python proof assertions.
    if "collect.rs:1015:" in text and "planned C missing" in text:
        return "planned C missing"
    if "collect.rs:1015:" in text and "left == right" in text and "  left:" in text:
        return "C mismatch "+text.split("  left:",1)[-1].split("note:")[0].strip()
    return None


def reproduce(name):
    original=JOB/"failures/21092-1797312365220714900.json.gz"
    data=read(original)
    code=signature(data["error"])
    assert code
    lab=ReplayLab("build3",JOB/"reproduction"/name/"runtime")
    queue=iter(data["requests"])
    def choose(req):
        answer=next(queue)
        assert sig(req)==answer["request"]
        return answer["choice"],answer
    try:
        try:
            lab.play(data["seed"],choose,data["options"]["audit_force"],True)
        except RuntimeError as e:
            assert signature(str(e))==code
            assert next(queue,None) is None and lab.bridge.requests==data["requests"]
            print(put(JOB/"reproduction"/name/"verified-rejection.json",dict(original=pin(original),
                  code=code,requests=len(data["requests"]),prefix=len(data["options"]["audit_force"]))))
        else:
            raise AssertionError("not reproducible")
    finally:
        lab.close()


if __name__=="__main__":
    reproduce(sys.argv[1])
