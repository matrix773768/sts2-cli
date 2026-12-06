"""Frozen SEARCH-1 R0 plus an optional candidate-conditioned resource reader."""
from collections import Counter
from math import sqrt
from time import perf_counter_ns

import torch
from torch import nn

import general_paths
from shared_model import Encoder,FEATURE_DIM,PLAIN_POWERS,PLAIN_RELICS,architecture,facts
from shared_model import KNOWN_NO_DRAW

HEADS=4
WIDTH=8
DRAW_ZONES=("top","bag","bottom","discard")
ALL_ZONES=("hand","play","discard","exhaust","top","bottom","bag")
# Narrow audited reference law. Pommel Strike can settle the combat before
# its draw. Other cards can fire intervening hooks or choice callbacks.
DIRECT_DRAW={"ShrugItOff","Skim","BattleTrance","Finesse"}
SAFE_DRAW_POWERS=PLAIN_POWERS|{"Plating","Thorns"}
SAFE_DRAW_RELICS=PLAIN_RELICS|{"BloodVial","PotionBelt","Strawberry","Pear","Mango","OldCoin","ParryingShield","RedMask","NeowsTorment"}
META=12


def bucket_size(b, zone):
    return sum(n for _,n in b["bag"]) if zone=="bag" else len(b[zone])


def draw_law(b,a,info):
    """Marginals for a single audited draw invocation. Unknown is represented by None."""
    zones={z:bucket_size(b,z) for z in DRAW_ZONES}
    h=b["hand"]
    hand_slot=a["hand_slot"]
    remain=len(h)-int(hand_slot is not None)
    card=h[hand_slot] if hand_slot is not None else None
    kind=card["kind"] if card else None
    power=dict(b["powers"])
    no_draw=power.get("NoDraw",0)>0
    clean=(b["choice"] is None and card is not None and card["affliction"]=="None" and
           card["replay"]==0 and not card["enchantments"] and
           set(power)<=SAFE_DRAW_POWERS and {k for k,_ in b["relics"]}<=SAFE_DRAW_RELICS)
    requested=info["draw_request"]
    if not clean or requested is None or kind not in DIRECT_DRAW|KNOWN_NO_DRAW:
        return [None]*sum(zones.values()),"unsupported_hook_or_request",remain
    if no_draw:return [0.]*sum(zones.values()),"native_no_draw",remain
    demand=min(requested,max(0,10-remain))
    if demand==0:return [0.]*sum(zones.values()),"known_zero_or_full_hand",remain
    # Native first exhausts the known top, uniform unknown segment and known
    # bottom. A subsequent reshuffle uses only the current discard here.
    n_top=min(zones["top"],demand)
    demand-=n_top
    n_bag=min(zones["bag"],demand)
    demand-=n_bag
    n_bottom=min(zones["bottom"],demand)
    demand-=n_bottom
    n_discard=min(zones["discard"],demand)
    special=n_discard and any(any(name=="PerfectFit" for name,_ in x["enchantments"]) for x in b["discard"])
    discard_law=[None]*zones["discard"] if special else [n_discard/max(1,zones["discard"])]*zones["discard"]
    probability=([1.]*n_top+[0.]*(zones["top"]-n_top)+
                 [n_bag/max(1,zones["bag"])]*zones["bag"]+
                 [1.]*n_bottom+[0.]*(zones["bottom"]-n_bottom)+
                 discard_law)
    code="partial_shuffle_hook" if special else "clean_reshuffle" if n_discard else "clean_current_pile"
    return probability,code,remain


class ResourceEncoder(Encoder):
    """Capture the exact inherited player-side entity context once per public state."""
    @torch.no_grad()
    def material(self, context, deck, actions):
        t=perf_counter_ns()
        player_rows=[]
        def capture(_layer,_input,out):
            if not player_rows:player_rows.append(out)
        cb=self.shared.player.register_forward_hook(capture)
        try:
            base=self.features(context,deck,actions)
        finally:
            cb.remove()
        entities,=player_rows
        b=context["board"]
        rows={}
        offset=1+len(deck)
        for z in ALL_ZONES:
            count=bucket_size(b,z)
            rows[z]=entities[offset:offset+count]
            offset+=count
        resource=torch.cat([rows["hand"]]+[rows[z] for z in DRAW_ZONES])
        n_h=len(rows["hand"])
        d_n=len(resource)-n_h
        weights=torch.zeros((len(actions),len(resource),3),dtype=torch.float32)
        features=[]
        action_map={s["native"]:s for s in context["actions"]}
        report=[]
        for i,idx in enumerate(actions):
            a=action_map[idx]
            _,_,info=facts(b,a)
            law,code,rem=draw_law(b,a,info)
            assert len(law)==d_n
            weights[i,:n_h,0]=1
            if a["hand_slot"] is not None:weights[i,a["hand_slot"],0]=0
            known=[0. if x is None else x for x in law]
            unknown=[float(x is None) for x in law]
            if law:
                weights[i,n_h:,1]=torch.tensor(known)
                weights[i,n_h:,2]=torch.tensor(unknown)
            card=b["hand"][a["hand_slot"]] if a["hand_slot"] is not None else None
            removed_known=card is None or (card["replay"]==0 and not card["enchantments"] and
                               card["affliction"]=="None" and card["kind"] in DIRECT_DRAW|KNOWN_NO_DRAW)
            policy_block=info["known_block"]
            if (policy_block is None and removed_known and card is not None and card["kind"]=="ShrugItOff"
                    and b["choice"] is None and {k for k,_ in b["powers"]}<=SAFE_DRAW_POWERS
                    and {k for k,_ in b["relics"]}<=SAFE_DRAW_RELICS):
                own=dict(b["powers"])
                policy_block=max(0,card["block"]+own.get("Dexterity",0))
                if own.get("Frail",0)>0: policy_block=policy_block*3//4
            features.append([rem/10.,d_n/35.,*(bucket_size(b,z)/18. for z in DRAW_ZONES),
                             sum(known)/8.,sum(unknown)/35.,int(code not in ("unsupported_hook_or_request","partial_shuffle_hook")),
                             int(removed_known),(policy_block or 0)/25.,int(policy_block is not None)])
            report.append(dict(code=code,hand=rem,draw_weights=law,hand_binding=a["hand_slot"],
                              payment_energy=info["payment_energy"],draw_request=info["draw_request"],block=policy_block))
        self.clock["resource_total_ns"]+=perf_counter_ns()-t
        return dict(base=base,resource=resource,weights=weights,meta=torch.tensor(features,dtype=torch.float32),facts=report)


class R0(nn.Module):
    def __init__(self):
        super().__init__()
        self.base=architecture()

    def forward(self, common, entity=None, match=None, weights=None, meta=None):
        return self.base(common).flatten()


class R1(R0):
    def __init__(self):
        super().__init__()
        self.query=nn.Linear(FEATURE_DIM,HEADS*WIDTH)
        self.kv=nn.Linear(40,2*HEADS*WIDTH)
        self.fuse=nn.Sequential(nn.Linear(48+3*HEADS*WIDTH+META,32),nn.SiLU(),nn.Linear(32,1))
        nn.init.zeros_(self.fuse[-1].weight)
        nn.init.zeros_(self.fuse[-1].bias)

    def reads(self, common, entity, match, weights):
        q=self.query(common).reshape(-1,HEADS,WIDTH)
        can=self.kv(entity).reshape(entity.shape[0],entity.shape[1],2,HEADS,WIDTH)
        key,value=can[match].unbind(2)
        scores=(q[:,None]*key).sum(-1)/sqrt(WIDTH)
        # Weight channel 0 = remaining hand, 1 = known draw marginals,
        # 2 = unknown support. Channel 2 is never a draw probability.
        return torch.einsum("bnh,bnz,bnhd->bzhd",scores,weights,value).flatten(1)

    def forward(self, common, entity, match, weights, meta):
        hidden=self.base[:3](common)
        base=self.base[3](hidden).flatten()
        readout=self.reads(common,entity,match,weights)
        return base+self.fuse(torch.cat((hidden,readout,meta),-1)).flatten()


def make_model(name):
    return R1() if name=="R1" else R0()


def inputs(value):
    return (value["base"],value["resource"][None],torch.zeros(len(value["base"]),dtype=torch.long),
            value["weights"],value["meta"])


class Judge:
    def __init__(self,model,kind,threshold,admit=False):
        self.model=model.eval()
        self.kind=kind
        self.threshold=threshold
        self.admit=admit
        self.encoder=None
        self.clock=Counter()

    @torch.inference_mode()
    def __call__(self,ctx,deck,best,values,backbone):
        start=perf_counter_ns()
        if self.encoder is None:self.encoder=(ResourceEncoder if self.kind=="R1" else Encoder)(backbone)
        if self.kind=="R1":
            v=self.encoder.material(ctx,deck,[ctx["actor"]])
            x=inputs(v)
        else:
            x=(self.encoder.features(ctx,deck,[ctx["actor"]]),)
        mid=perf_counter_ns()
        r=ctx["board"]["hp"]-float(self.model(*x)[0])*8
        end=perf_counter_ns()
        gap=values[best]-r
        moved=self.admit and gap>self.threshold
        return best+len(values)*moved,dict(f=r,d=values[best],gap=gap,released=bool(moved),options=len(values),
                        cost_ns=end-start,head_ns=end-mid,native=ctx["actor"])
