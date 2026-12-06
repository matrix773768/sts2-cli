"""Use the exact compact J-B scorer and the independent 12G physical verifier."""
from collections import Counter
from time import perf_counter
from shared_paths import OUT, RAW, open_pin, read
from runtime_audit import Runtimes as Base, Lane, Native, p
import pipeline


class Runtime(Base):
    def __init__(self):
        pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
        super().__init__()
        self.research=open_pin(read(OUT/"build.json")["binary"])

    def __enter__(self):
        return self

    def __exit__(self,*exception):
        self.close()

    def reset(self):
        super().reset()
        worker=getattr(self.local,"deployment_worker",None)
        if worker is not None:
            try:
                worker.close()
            finally:
                self.workers.remove(worker)
                del self.local.deployment_worker
                del self.local.deployment_lane

    def deployment(self, job, scorer):
        lane=getattr(self.local,"deployment_lane",None)
        if lane is None:
            lane=self.local.deployment_lane=Lane("O96","compact")
            lane.sc.model.load_state_dict(self.model)
            worker=Native(self.research,True)
            self.local.deployment_worker=worker
            self.workers.append(worker)
        lane.clock=Counter()
        t=perf_counter()
        stamps=[]
        def score(packet):
            i,values=lane.score(packet)
            if "r_context" not in packet:
                return i,values
            r=packet["r_context"]
            answer,info=scorer(r,packet["deck"],i,values,lane.sc.model)
            stamps.append(info)
            return answer,values
        world,menu,_=self.local.deployment_worker.run(dict(job,open=True,search=True,transition_limit=96,
                                                          s1_release=True),score,lane.outer,lane.clock)
        return world,menu,stamps,dict(lane.clock,play_s=perf_counter()-t)
