"""Score actual C menus once with the frozen base and an optional learned residual."""

import time
from collections import Counter

import numpy as np
import torch

from fv_contract import ASSET, EXE, OUT, read, sha
from fv_model import Residual, collate_context, encode_context
from fv_runtime import engine_stamp,p,simulate


def choose(scores,ends):
    eligible=[i for i,b in enumerate(ends) if not b.get('terminal') or b['hp']>0] or list(range(len(ends)))
    return max(eligible,key=scores.__getitem__)


def load_weight(entry):
    name=ASSET/entry['path']
    assert sha(name)==entry['sha256']
    weight=torch.load(name,map_location='cpu',weights_only=False)
    assert weight['signature']['native']==engine_stamp()
    model=Residual().eval()
    model.load_state_dict(weight['model'])
    return model


class Scorer:
    def __init__(self,weights=None):
        self.base=p.value()
        self.outer=p.native.scorer()
        self.frozen=read(OUT/'protocol.json')['frozen']
        self.nets={} if weights is None else {k:load_weight(v) for k,v in weights.items()}
        self.zero=Residual().eval()
        self.exe=read(OUT/'build.json')['executable']
        assert sha(EXE)==self.exe['sha256']

    @torch.inference_mode()
    def scores(self,query,arms):
        ends=[option['end'] for option in query['c_menu']]
        packets=query.get('future_packets')
        tick=time.perf_counter_ns()
        old=self.base.values(ends,query['deck'])
        live=[i for i,b in enumerate(ends) if not b.get('terminal')]
        stamps=Counter(base_forward=int(bool(live)),base_rows=len(live),base_ns=time.perf_counter_ns()-tick,
                       scoreable=len(ends),real_terminal=len(ends)-len(live))
        result={k:old.copy() for k in arms}
        residual_arms=[k for k in arms if k in ('B','C','Z')]
        if not residual_arms or not live:return result,dict(stamps)
        if any(k in ('C','Z') for k in arms):
            assert len(packets)==len(ends)
            for i in live:
                event=packets[i]
                assert event and event['approx']
                stamps.update(probe_C=1,probe_covered=int(event.get('setup') is not None),
                              probe_transitions=event['transitions'],probe_attempts=event.get('attempts',0))
                for name,ns in zip(('prepare_ns','screen_ns','native_trial_ns','mechanism_projection_ns'),event['times'],strict=True):
                    stamps[name]+=ns

        tick=time.perf_counter_ns()
        # The exact frozen scorer already materialized the same public state encoding.
        public=self.base.local.rows
        deck_key=p.orjson.dumps(query['deck'])
        deck_ids=[public.card(c) for c in query['deck']]
        indices=[public.encode(ends[i],deck_ids,deck_key) for i in live]
        item=np.zeros((len(live),max(map(len,indices))),np.int32)
        for row,x in enumerate(indices):item[row,:len(x)]=x
        group_count=max(2,1+max(len(ends[i]['enemies']) for i in live))
        table=public.materialize()
        tensor=torch.from_numpy(item)
        stamps['feature_encode_ns']+=time.perf_counter_ns()-tick
        for arm in residual_arms:
            tick=time.perf_counter_ns()
            inputs=collate_context([encode_context(ends[i],None if arm=='B' else packets[i]) for i in live])
            values=[torch.from_numpy(t) for t in inputs]
            stamps['feature_encode_ns']+=time.perf_counter_ns()-tick
            model=self.zero if arm=='Z' else self.nets[arm]
            tick=time.perf_counter_ns()
            corrections=model(table,tensor,group_count,*values).tolist()
            stamps['residual_forward_ns']+=time.perf_counter_ns()-tick
            stamps.update(residual_forwards=1,residual_rows=len(live))
            for i,r in zip(live,corrections,strict=True):result[arm][i]+=r
        return result,dict(stamps)

    def run(self,arm,jobs,cap=32,collect=False,all_arms=None):
        if arm in ('12C','P10'):
            return self.legacy(arm,jobs,collect)
        if arm in ('A','B'):
            native=ASSET/self.frozen['open']['path']
        else:
            native=EXE
        if arm.startswith('O'):cap=int(arm[1:])
        if arm not in ('A','B','C','Z','O48','O64','O96'):raise ValueError(arm)
        if arm not in ('O48','O64','O96'):assert cap==32
        score_arm='A' if arm.startswith('O') else arm
        records=[]

        def pick(query):
            scores,cost=self.scores(query,all_arms or [score_arm])
            ends=[o['end'] for o in query['c_menu']]
            indices={k:choose(v,ends) for k,v in scores.items()}
            rows=dict(values=scores,selected=indices,cost=cost,score_only=query.get('score_only',False))
            if collect:rows['query']=query
            records.append(rows)
            return indices[score_arm]

        tasks=[dict(q,search=True,open=True,future_features=arm in ('C','Z'),transition_limit=cap) for q in jobs]
        worlds=simulate(tasks,score=pick,outer=self.outer,exe=native)
        predictions=iter(records)
        for w in worlds:
            for menu in w['search_log']:
                assert menu['stats']['steps']<=cap
                if 'chosen' in menu or 'score_only' in menu:
                    score=next(predictions)
                    assert menu.get('chosen',menu.get('score_only'))==score['selected'][score_arm]
                    menu['predictions']=score
        assert next(predictions,None) is None
        return worlds

    def legacy(self,arm,jobs,collect=False):
        if arm=='P10':
            from revised_probe import ProbeJudge
            judge=ProbeJudge(self.base,.1,collect)
        else:
            judge=p.Judge(self.base,.1,collect)
        engine=ASSET/self.frozen['12c' if arm=='12C' else 'p10']['path']
        worlds=simulate([dict(x,search=True,open=True,probe=True,transition_limit=32) for x in jobs],score=judge,
                        outer=self.outer,exe=engine)
        it=iter(judge.rows)
        for w in worlds:
            for menu in w['search_log']:
                if 'chosen' in menu or 'score_only' in menu:
                    row=next(it)
                    assert menu.get('chosen',menu.get('score_only'))==row['chosen']
                    menu['predictions']=dict(cost=row['cost'],selected={arm:row['chosen']})
        assert next(it,None) is None
        return worlds
