"""Frozen BV64-PROGRESS public spectra and the matching OV64 input path."""
from collections import OrderedDict
from time import perf_counter

import numpy as np
import torch

from op_paths import BS, OUT, POLICY, open_pin, read, sha
from bs_model import model as bv_model
from bv_features import Codec, slug
from infer_bv import Predictor
from model_bv import derived
from ov_features import KIND, candidate_input, query_ids, query_lock
from ov_labels import FeatureRows


class ProgressBV:
    def __init__(self, device, cache_limit=12288):
        self.device=device
        self.panel=query_lock()
        self.cache=OrderedDict()
        self.cache_limit=cache_limit
        self.hits=0
        self.misses=0
        self.native_model_s=0.
        lock=read(OUT/"source-lock.json")["models"]["PROGRESS"]
        sealed=read(BS/"model-sealed.json")
        assert sealed["best"]["BV64-PROGRESS"]["file"]==lock
        pack=torch.load(open_pin(lock),map_location="cpu",weights_only=True)
        assert pack["step"]==12288 and pack["freeze"]==sealed["freeze"]
        self.model=bv_model("BV64-PROGRESS",pack["weights"],device).eval()

    @torch.inference_mode()
    def score_states(self,states):
        if not states:
            return []
        codec=Codec()
        builds={}
        queries={}
        bidx=[]
        qidx=[]
        panels=[]
        groups=("deck","relics","potions","potion_slots")
        contexts=("max","gold","belt","ascension","region")
        for s in states:
            build=slug(tuple(s[k] for k in groups))
            if build not in builds:
                builds[build]=codec.add_build(s)
            bidx.append(builds[build])
            panel=query_ids(self.panel,s)
            assert len(panel)==5
            panels.append(panel)
            request=[]
            context=tuple(s[k] for k in contexts)
            for ix in panel:
                enc=self.panel[ix][0]
                for hp in (s["max"],s["hp"]):
                    key=(enc,hp,context)
                    if key not in queries:
                        queries[key]=codec.add_query(s,enc,"public",hp,Predictor.resolve(s,enc,hp))
                    request.append(queries[key])
            qidx.append(request)
        book=codec.arrays(self.device)
        tick=perf_counter()
        unique=book.builds(torch.arange(len(builds),device=self.device))
        entities=self.model.encode_build(unique)
        resources=self.model.encode_resources(unique)
        ix=torch.tensor(bidx,device=self.device)
        e=tuple(x[ix] for x in entities)
        r=resources[ix]
        q=book.queries(torch.tensor(qidx,device=self.device))
        raw=self.model.score_queries(e,r,q).reshape(-1,10,3)
        p,l,w=derived(raw[...,:2].reshape(-1,2),(q[-1][...,0]*100).reshape(-1))
        mask=torch.tensor([[self.panel[i][2]=="Boss" for i in row] for row in panels],device=self.device)
        z=raw[...,2].reshape(-1,5,2).sigmoid()*mask.unsqueeze(-1)
        spectrum=torch.cat((torch.stack((p,l,w),-1).reshape(-1,5,2,3),z.unsqueeze(-1)),-1).cpu().numpy()
        encoded=torch.cat((e[2],r),-1).cpu().numpy()
        self.native_model_s+=perf_counter()-tick
        return [(encoded[i].copy(),np.asarray(panel,np.uint8),spectrum[i].copy()) for i,panel in enumerate(panels)]

    def many(self,states):
        keys=[slug(s) for s in states]
        answers={}
        pending={}
        for key,state in zip(keys,states,strict=True):
            if key in self.cache:
                answers[key]=self.cache[key]
                self.cache.move_to_end(key)
                self.hits+=1
            else:
                pending[key]=state
        self.misses+=len(pending)
        for key,value in zip(pending,self.score_states(list(pending.values())),strict=True):
            answers[key]=value
            self.cache[key]=value
            if len(self.cache)>self.cache_limit:
                self.cache.popitem(last=False)
        return [answers[key] for key in keys]


class Online:
    def __init__(self, name, bv):
        from op_model import OVProgress
        self.bv=bv
        self.timing={}
        seal=read(OUT/"model-sealed.json")
        assert seal["policy"]==sha(POLICY) and seal["freeze"]==sha(OUT/"training-freeze.json")
        arm=name.split("-")[0]
        pack=torch.load(open_pin(seal["best"][arm]["file"]),weights_only=True,map_location="cpu")
        assert pack["freeze"]==seal["freeze"] and pack["step"]==seal["best"][arm]["step"]
        self.network=OVProgress(pack["weights"]["build.0.weight"].numel()).eval()
        self.network.load_state_dict(pack["weights"],strict=True)

    @torch.inference_mode()
    def score(self, public, nodes, options, kind, behavior, floor, total):
        begin=perf_counter()
        prior_bv_s=self.bv.native_model_s
        if kind not in KIND or behavior!=0 or not 0<=floor<=total or total<=0:
            raise ValueError("unsupported public menu or Act-I boundary")
        bank=FeatureRows(self.bv)
        for item in options:
            if item.get("node") is not None and (kind!="route" or item["node"] not in public["moves"]):
                raise ValueError("outgoing route is not present in the native public map")
            inputs=candidate_input(public,nodes,item,behavior,kind,floor,total)
            if not bank.add(inputs,(np.zeros(18,np.float32),np.zeros(18,bool),[None]*3),dict(seed=0)):
                raise ValueError("missing public BV64 Query")
        data,_=bank.tensor()
        prep=perf_counter()
        old,new,route=(data[k] for k in ("original","projected","graph"))
        args=(data["state"][old],data["state"][new],data["graphs"][route],
              *(data[k] for k in ("kind","action","phase","boss","scalars")),
              data["bv"][old],data["bv"][new],data["query"][old].astype(np.int64))
        output=self.network(*(torch.from_numpy(x) for x in args),main_only=True)[0][:,3:6].sigmoid().tolist()
        bv_s=self.bv.native_model_s-prior_bv_s
        self.timing=dict(BV_s=bv_s,public_preparation_s=max(0.,prep-begin-bv_s),OV_s=perf_counter()-prep)
        return [dict(id=a["id"],action=a["action"],remaining_floors=f*total,terminal_boss_progress=z,
                     real_boss_win=w,diagnostic_mix=f+z+2*w) for a,(f,z,w) in zip(options,output,strict=True)]
