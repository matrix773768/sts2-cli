"""Reuse exact evaluator inputs without changing batch dimensions or the CPU model."""
import numpy as np
import orjson
import torch

from exact_score import PublicRows


@torch.inference_mode()
def reused_values(self, boards, deck):
    where=[i for i,b in enumerate(boards) if b.get("terminal") is not True]
    values=[float(b["hp"]) for b in boards]
    if not where:
        return values
    context=getattr(self.local,"rows",None)
    if context is None or len(context.table)>50000:
        context=PublicRows()
        self.local.rows=context
    key=orjson.dumps(deck)
    previous=getattr(context,"tp3_deck",None)
    if previous is None or previous[0]!=key:
        previous=(key,[context.card(card) for card in deck])
        context.tp3_deck=previous
    rows=[context.encode(boards[i],previous[1],key) for i in where]
    shape=(len(rows),max(map(len,rows)))
    size=shape[0]*shape[1]
    scratch=getattr(context,"tp3_indices",None)
    if scratch is None or len(scratch)<size:
        scratch=np.empty(size,dtype=np.int32)
        context.tp3_indices=scratch
    arr=scratch[:size].reshape(shape)
    arr.fill(0)
    for i,row in enumerate(rows):
        arr[i,:len(row)]=row
    groups=1+max(len(boards[i]["enemies"]) for i in where)
    # The frozen CPU call and tolist finish before the next invocation can
    # reuse this worker's contiguous array. No request is combined or resized.
    predictions=self.model(context.materialize(),torch.from_numpy(arr),groups).tolist()
    for i,prediction in zip(where,predictions,strict=True):
        values[i]-=prediction
    return values


def install(lanes, shadow):
    for lane in lanes.values():
        scorer=lane.sc
        reference=scorer.values

        def newer(boards,deck,scorer=scorer,reference=reference):
            result=reused_values(scorer,boards,deck)
            if shadow and orjson.dumps(result)!=orjson.dumps(reference(boards,deck)):
                raise RuntimeError("CPU evaluator reusable inputs differ from frozen values")
            return result

        scorer.values=newer
