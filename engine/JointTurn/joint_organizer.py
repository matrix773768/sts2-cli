"""Joint set beam, autoregressive target allocation and pre-search uncertainty budgets."""
from itertools import combinations
from math import exp
from threading import local
import time
import numpy as np
import torch
from actor import Actor
from joint_features import encode,pack

def margin_weight(gap):
    return exp(-min(max(gap,0),12))

def allocate(limit,weights):
    minimum={key:min(3,limit//len(weights)) for key in weights}
    rest=limit-sum(minimum.values())
    mass=sum(weights.values())
    extra={k:rest*v/mass for k,v in weights.items()}
    out={k:minimum[k]+int(extra[k]) for k in weights}
    order=sorted(weights,key=lambda k:-(extra[k]-int(extra[k])))
    for k in order[:limit-sum(out.values())]:out[k]+=1
    return out

class Organizer:
    def __init__(self,path,reveal_margin=1.1,order_margin=.40):
        self.net=Actor().eval()
        self.net.load_state_dict(torch.load(path,map_location="cpu",weights_only=False)["model"])
        self.reveal_margin=reveal_margin;self.order_margin=order_margin
        self.local=local()
    @torch.inference_mode()
    def signals(self,obs):
        start=time.perf_counter_ns()
        r,g,h,e=pack([encode(obs)])
        encoded=time.perf_counter_ns()
        out=self.net(torch.from_numpy(r),torch.from_numpy(g).long(),torch.from_numpy(h).long(),torch.from_numpy(e).long())
        computed=self.net
        x,foes,alive,use,joint,base,order=out
        parts=[use,joint,base,order,computed.target_set(x),computed.target_k(foes),
                computed.target_prev(x),computed.target_prev_card(x),computed.target_prev_enemy(foes)]
        values=[r[0].cpu().numpy() for r in parts]
        self.local.encode_ns=encoded-start
        self.local.forward_ns=time.perf_counter_ns()-encoded
        return values
    def __call__(self,obs,request):
        assert "uids" not in obs and "enemy_ids" not in obs
        mode=request["mode"];limit=int(request["limit"]);board=obs["board"];hand=board["hand"]
        u,joint,t,o,setaff,key,prevq,prevc,preve=self.signals(obs)
        n=len(hand);options={};aux=[];end=None
        for a,i,j in obs["legal"]:
            if i>=0:options.setdefault(i,{})[j]=a
            elif i==-1:end=a
            else:aux.append(a)
        alive=[i for i,e in enumerate(board["enemies"]) if e["hp"]>0]
        def targets(i):
            legal=options.get(i)
            if legal:return tuple(legal)
            if hand[i]["target"] in ("Enemy","AnyEnemy"):return tuple(alive)
            return (-1,)
        sets=[((),0.)]
        for i in range(n):
            next_rows=[]
            for sub,score in sets:
                sign=np.full(i,-1.,dtype=np.float32);sign[list(sub)]=1.
                delta=float(u[i]+(joint[i,:i]@sign)/max(1,i)**.5)
                next_rows.extend([(sub,score),(sub+(i,),score+delta)])
            sets=sorted(next_rows,key=lambda p:(-p[1],p[0]))[:10]
        if mode=="refresh":
            fixed=tuple(request.get("left",[]));best=sets[0][0]
            if request.get("intent")=="resources":
                sub=tuple(sorted(set(fixed)|{i for i in best if i in options and u[i]>0}))
            else:sub=fixed
            sets=[(sub,sets[0][1])]
        def plan(sub,tag,alter=None,reverse=None,auxiliary=-1,roll=False):
            sub=tuple(sorted(sub))
            priority=sorted(sub,key=lambda i:(-sum(float(o[i,j]) for j in sub),i))
            if reverse and reverse[0] in priority and reverse[1] in priority:
                a,b=map(priority.index,reverse);priority[a],priority[b]=priority[b],priority[a]
            pressure=np.zeros((key.shape[0],prevc.shape[1]),np.float32);occupancy=np.zeros((key.shape[0],1),np.float32)
            context=setaff[list(sub)].mean(0)@key.T*.2 if sub else np.zeros(key.shape[0])
            scores={};slots={}
            for i in priority:
                vals=t[i]+context+prevq[i]@(pressure+preve*occupancy).T*.23
                order=sorted(targets(i),key=lambda j:(-float(vals[j]) if j>=0 else 0,j))
                scores[i]=vals
                if alter and alter[0]==i:
                    j=alter[1];order=[j]+[v for v in order if v!=j]
                if order and order[0]>=0:
                    j=order[0];pressure[j]+=prevc[i];occupancy[j]+=1
                slots[i]=order
            edges=[]
            for i,j in combinations(sub,2):
                m=float(o[i,j]);a,z=(i,j) if m>=0 else (j,i)
                if reverse in ((i,j),(j,i)):a,z=z,a
                if abs(m)>=.7 or reverse in ((i,j),(j,i)):edges.append([a,z,abs(m)])
            return dict(sub=list(sub),priority=priority,edges=edges,targets=[slots[i] for i in sub],aux=auxiliary,roll=roll,tag=tag),scores
        best=sets[0][0];root,ts=plan(best,"core",roll=True)
        if mode=="refresh":return {"plans":[root]}
        legal_best=[i for i in root["priority"] if i in options]
        top=legal_best[0] if legal_best else None
        target0=root["targets"][best.index(top)] if top is not None else []
        primary=next((options[top][j] for j in target0 if j in options[top]),None) if top is not None else None
        gap_order=min([float(o[top,i]) for i in legal_best[1:]],default=4.) if top is not None else -4.
        chosen_targets=[j for j in target0 if j in options.get(top,{})]
        gap_target=float(ts[top][chosen_targets[0]]-ts[top][chosen_targets[1]]) if len(chosen_targets)>=2 and min(chosen_targets)>=0 else 4.
        plausible=(top is not None and float(u[top])>=self.reveal_margin and gap_order>=self.order_margin and gap_target>=.1 and board["choice"] is None)
        commit=primary if plausible else None
        # Probe only a proposed commitment and one alternative with the same
        # public decision dimensions. Uncertain decisions follow the frozen fallback.
        preflight=[primary] if plausible and primary is not None else []
        if preflight:
            alt=next((options[top][j] for j in chosen_targets[1:] if options[top][j]!=primary),None)
            if alt is None and len(legal_best)>1:
                alt=next(iter(options[legal_best[1]].values()))
            if alt is not None:preflight.append(alt)
        decision=dict(first=primary,hand=top,order_gap=gap_order,target_gap=gap_target,use=float(u[top]) if top is not None else None,eligible=plausible)
        if mode=="B":
            return dict(limit=limit,plans=[],dimensions={},proposal_counts={},commit=commit,preflight=preflight,decision=decision)
        use_choices=[]
        for sub,score in sets[1:]:
            use_choices.append((sets[0][1]-score,plan(sub,"use",roll=True)[0]))
        if n:
            weakest=min(range(n),key=lambda i:abs(float(u[i])))
            use_choices.append((abs(float(u[weakest])),plan(set(best)^{weakest},"use",roll=True)[0]))
            # Preserve a proposal for every public native mechanism and each current card.
            for i in range(n):use_choices.append((abs(float(u[i])),plan((i,),"use",roll=True)[0]))
        target_choices=[]
        for i,options_i in zip(best,root["targets"]):
            if options_i and options_i[0]>=0:
                for j in options_i[1:]:
                    gap=float(ts[i][options_i[0]]-ts[i][j])
                    target_choices.append((abs(gap),plan(best,"target",(i,j))[0]))
        order_choices=[(abs(float(o[i,j])),plan(best,"order",reverse=(i,j))[0]) for i,j in combinations(best,2)]
        aux_choices=[(0.,plan(best,"aux",auxiliary=a,roll=True)[0]) for a in aux]+[(1.,plan((),"aux")[0])]
        lists={"use":use_choices,"target":target_choices,"order":order_choices,"aux":aux_choices}
        counts={k:len(v) for k,v in lists.items()}
        dims={"reference":min(8,limit//4),"core":min(7,limit//4)}
        rem=limit-sum(dims.values())-len(preflight)
        if rem<0:raise ValueError(rem)
        active={k:v for k,v in lists.items() if v}
        adaptive=mode in ("D","T")
        weight={k:(1+3*margin_weight(min(x[0] for x in v)) if adaptive else 1.) for k,v in active.items()}
        dims.update(allocate(rem,weight))
        plans=[root];seen=set()
        for candidates in lists.values():candidates.sort(key=lambda row:row[0])
        while any(lists.values()):
            available=[k for k,v in lists.items() if v]
            key0=(max(available,key=lambda k:dims.get(k,0)*margin_weight(lists[k][0][0])/(1+sum(p["tag"]==k for p in plans))) if adaptive else available[0])
            _,entry=lists[key0].pop(0)
            ident=(tuple(entry["sub"]),tuple(map(tuple,entry["targets"])),tuple(entry["priority"]),tuple(map(tuple,entry["edges"])),entry["aux"],entry["roll"],entry["tag"])
            if ident not in seen:seen.add(ident);plans.append(entry)
        return dict(limit=limit,plans=plans,dimensions=dims,proposal_counts=counts,commit=commit,preflight=preflight,
            decision=decision)
