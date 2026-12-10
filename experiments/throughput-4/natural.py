"""Small natural-run regression against the certified Act II official arm."""
from argparse import ArgumentParser
from contextlib import ExitStack

from state import ASSET, ROOT, open_pin, pin, read, save
from stability_entry import output
from act2_play import ARMS, BoundaryReplay, Lab, without_times
from audit_analysis import ORIGINS, compare, first_delta, get_arm, read_shard
from pool_bridge import Broker, PoolNative
from direct_pipe import DirectPool, DirectNative


class NaturalRun:
    def run(self, job, score, outer, clock, *, capture=False):
        self.requests=[]
        def dispatch(message):
            if "ov_menu" not in message:
                return outer(message)
            chosen,record=self.controller(message["ov_menu"])
            self.requests.append(record)
            return chosen
        return super().run(job,score,dispatch,clock,capture=capture)


class NaturalBridge(NaturalRun,PoolNative):
    pass


class DirectNaturalBridge(NaturalRun,DirectNative):
    pass


def roster():
    selected=[]
    counts={k:0 for k in ("dies-act1","dies-act2","clears-act2")}
    for part in read(ORIGINS["act2"])["parts"][:12]:
        ref=part["raw"]
        for row in read_shard(ASSET/ref["path"],ref["sha256"]):
            history=get_arm(row,"official")
            if not history.get("verified"):
                continue
            world=history["world"]
            status=world["status"]
            if status not in ("Death","Boss2Clear"):
                continue
            label=("clears-act2" if status=="Boss2Clear" else "dies-act2" if world["act2_milestones"]["boss1"] else "dies-act1")
            if counts[label]<2:
                selected.append((row["seed"],label,ref,history))
                counts[label]+=1
        if all(v==2 for v in counts.values()):
            break
    assert len(selected)==6,counts
    save(output()/"roster.json",dict(rule="first two certified cases in each terminal stratum in the archived ACT2 confirm order",
         cases=[dict(seed=seed,stratum=kind,history=ref) for seed,kind,ref,_ in selected],historical_plan=pin(ORIGINS["act2"])))
    return selected


def check_against_history(old, new):
    compared=compare(old,new)
    assert compared["resolved"] and compared["equal"],compared
    return compared


def equal_full(baseline, candidate):
    groups = {
        "world": ("status","steps","tape","cards","maps","ov_end","ov_fights","rows","search_log","settled","act2_milestones"),
        "result": ("b_receipts","c_receipts"),
    }
    for parent, fields in groups.items():
        for field in fields:
            left,right=(without_times(run[parent][field]) for run in (baseline,candidate))
            if left != right:
                path, expected, actual=first_delta(left,right)
                return dict(group=parent,field=field,path=path,expected=repr(expected)[:512],actual=repr(actual)[:512])
    return None


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("build")
    cli.add_argument("mode",choices=("pool","shared","compact"))
    cli.add_argument("--direct",action="store_true")
    cli.add_argument("--blocking-reader",action="store_true")
    args=cli.parse_args()
    assert args.build.isascii() and args.build.replace("-", "").isalnum()
    assert not args.blocking_reader or args.direct
    study=read(ROOT/"study.json")
    baseline=open_pin(study["assets"]["binary"])
    candidate=open_pin(read(ROOT/args.build/"artifact.json")["binary"])
    from audit_entry import ACT2
    standard=read(ACT2/"native-v3/artifact.json")
    proof=open_pin(standard["act2_proof"]["binary"])
    boundary=open_pin(standard["binary"])
    selected=roster()
    results=[]
    with ExitStack() as resources:
        previous=Lab(output()/"tmp"/"baseline",baseline,proof)
        resources.callback(previous.close)
        previous.boundary_proof.close()
        previous.boundary_proof=BoundaryReplay(boundary,True)
        lab=Lab(output()/"tmp"/"candidate",boundary,proof)
        # The independent milestone proof stays on the certified ACT2 binary.
        pool_type=DirectPool if args.direct else Broker
        native_type=DirectNaturalBridge if args.direct else NaturalBridge
        broker=pool_type(candidate,output()/"tmp"/"natural-native-pool",4,8,1)
        resources.callback(broker.close)
        bridge=lab.bridge
        lab.bridge=native_type(broker.specs()[0],blocking=args.blocking_reader) if args.direct else native_type(broker.specs()[0])
        bridge.close()
        if args.mode in ("shared","compact"):
            from score_bridge import ScoreService, attach
            scorer=ScoreService(1,args.mode)
            resources.callback(scorer.close)
            remote=attach(lab.lanes,scorer.specs()[0])
            resources.callback(remote.close)
        resources.callback(lab.close)
        for i,(seed,kind,ref,old) in enumerate(selected):
            runs=[]
            for engine in (previous,lab):
                result=engine.cross_act(seed,ARMS["Legacy-A2"],chance=True,match_legacy=False)
                result["result"].pop("world",None)
                dest=output()/f"{i:02}-{'baseline' if engine is previous else 'candidate'}.json.gz"
                save(dest,result)
                assert result["verified"],result.get("error")
                check_against_history(old,result)
                runs.append((dest,result))
            difference=equal_full(runs[0][1],runs[1][1])
            if difference is not None:
                save(output()/"first-difference.json",dict(seed=seed,comparison=difference,
                    baseline=pin(runs[0][0]),candidate=pin(runs[1][0])))
                raise RuntimeError(f"natural FULL differs on seed {seed}")
            results.append(dict(seed=seed,group=kind,history=ref,baseline=pin(runs[0][0]),candidate=pin(runs[1][0])))
            print(seed,kind,"matched natural FULL",flush=True)
    guard=read(output()/"pool-control.json")
    assert guard["summary"]["completed"]==len(selected) and guard["exit"]==0 and not guard["broker_errors"]
    save(output()/"result.json",dict(cases=results,verified=len(results),independent_proof=pin(proof),boundary=pin(boundary)))


if __name__=="__main__":
    main()
