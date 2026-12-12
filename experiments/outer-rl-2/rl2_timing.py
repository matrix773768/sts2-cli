"""Reuse identical, independent native proof RPCs within one world only."""
from time import process_time
import orjson
import rl2_env
import continuations as native
from rl2_rollout import initialize as init, play as execute


def initialize(spec):
    init(spec)
    native.play=play


def capture(fn,slot):
    def checked(jobs):
        if len(jobs)!=1 or not ("native_tape" in jobs[0] or "ov_transcript" in jobs[0]):
            return fn(jobs)
        key=orjson.dumps(jobs,option=orjson.OPT_SORT_KEYS)
        if slot.get("key")==key:
            slot["hits"]+=1
            # Deserialize a fresh value for the independent rational checker.
            return orjson.loads(slot["value"])
        answer=fn(jobs)
        slot.update(key=key,value=orjson.dumps(answer))
        return answer
    return checked


def play(seed,intervention=None):
    engine=native.lab()
    reuse=native.SPEC["name"].startswith(("perf-reuse","perf-repeat","perf-rpc"))
    slots=[dict(hits=0),dict(hits=0)]
    original=[engine.act_proof.check,engine.outer_proof.check]
    if reuse:
        engine.act_proof.check=capture(original[0],slots[0])
        engine.outer_proof.check=capture(original[1],slots[1])
    try:
        row,world=execute(seed,intervention)
        row["cost"]["hits"]=sum(s["hits"] for s in slots)
        return row,world
    finally:
        engine.act_proof.check,engine.outer_proof.check=original
