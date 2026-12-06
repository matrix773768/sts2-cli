"""Differentiable SEARCH-2.1 shared forward, plus the original CombatValue C path."""
import torch
from torch import nn

from joint_paths import OUT, SEARCH21, open_pin, read
from draw_model import R1P
from pipeline import p
from shared_model import ZONES, token

ZONE_IDS=tuple(token(z) for z in ZONES)


class JointValue(nn.Module):
    def __init__(self):
        super().__init__()
        self.c=p.value().model
        self.r=R1P()
        self.register_buffer("zone_ids",torch.tensor(ZONE_IDS,dtype=torch.long),persistent=False)

    def parameter_groups(self):
        return dict(shared=[v for k,v in self.c.named_parameters() if not k.startswith("head.")],
                    c=list(self.c.head.parameters()),r=list(self.r.parameters()))

    def freeze_shared(self,freeze):
        for v in self.parameter_groups()["shared"]:
            v.requires_grad_(not freeze)

    def c_losses(self, data, ids):
        """C returns remaining loss in HP, unlike R which returns loss in units of eight."""
        live=ids>=0
        active=ids[live]
        result=data["table"].new_zeros(ids.shape)
        if len(active):
            cidx=data["ci"][active]
            values=self.c(data["table"],cidx,data["groups"])
            result=result.masked_scatter(live,values)
        return result

    def r_losses(self,data,actions):
        states,match=torch.unique(data["mapstate"][actions],sorted=True,return_inverse=True)
        common,entity,weights,meta=self.r_inputs(data,actions,states,match)
        return self.r(common,entity,match,weights,meta)

    def r_inputs(self,data,actions,states,match):
        table=data["table"]
        ids=data["ri"][states]
        r=table[ids.long()]
        g=r[...,0].long()
        valid=(ids!=0)[...,None]
        groups=data["groups"]
        net=self.c
        x=net.encode(torch.cat((net.ids(r[...,1:4].long()).flatten(-2),r[...,4:]),-1))

        def pool(y):
            out=y.new_zeros((len(states),groups,y.shape[-1]))
            return out.scatter_add(1,g[...,None].expand_as(y),y*valid)

        raw=pool(x)/5
        local=torch.cat((x,raw.gather(1,g[...,None].expand_as(x))),-1)
        p_local=net.player(local)
        e_local=net.enemy(local)
        pctx=pool(p_local)[:,0]/5
        ectx=pool(e_local)[:,1:]/2
        eall=net.read(torch.cat((ectx,ectx.sum(1,keepdim=True).expand_as(ectx)/3,
                                pctx[:,None].expand_as(ectx)),-1))
        active=torch.arange(groups-1,device=ectx.device)[None,:]<data["enemies"][states,None]
        battlefield=(eall*active[...,None]).sum(1)
        zone=((g==0)[...,None]&valid&(r[...,1,None].long()==self.zone_ids))
        means=torch.bmm(zone.transpose(1,2).to(p_local.dtype),p_local)
        means=means/zone.sum(1).clamp_min(1)[...,None]
        entities=p_local.gather(1,data["resources"][states,:,None].expand(-1,-1,p_local.shape[-1]))

        pin=data["place"][actions]
        action=p_local[match,pin.clamp_min(0)]*(pin>=0)[:,None]
        # Native pending choices use the same public card row codec as the exact CPU path.
        choice_ids=data["choice"][actions]
        choice_live=(choice_ids!=0)[...,None]
        q=table[choice_ids.long()]
        choice_x=net.encode(torch.cat((net.ids(q[...,1:4].long()).flatten(-2),q[...,4:]),-1))
        choice_y=net.player(torch.cat((choice_x,raw[match,0,None].expand_as(choice_x)),-1))
        action=action+(choice_y*choice_live).sum(1)/choice_live.sum(1).clamp_min(1)
        target=data["target"][actions]
        target_row=eall[match,target.clamp_min(0)]*(target>=0)[:,None]
        names=net.ids(data["action_ids"][actions]).flatten(-2)
        common=torch.cat((pctx[match],battlefield[match],target_row,action,
                          means[match].flatten(-2),names,data["numbers"][actions]),-1)
        return common,entities,data["weights"][actions],data["meta"][actions]


def initial():
    sources=read(OUT/"data-audit.json")
    r_ref=read(SEARCH21/"evaluation.json")["deployment"]
    assert r_ref["step"]==1024
    c_ref=sources["identity"]["weight"]
    model=JointValue()
    c=torch.load(open_pin(c_ref),map_location="cpu",weights_only=False)
    r=torch.load(open_pin(r_ref["weight"]),map_location="cpu",weights_only=False)
    assert r["frozen"]==c_ref
    model.c.load_state_dict(c["model"])
    model.r.load_state_dict(r["model"])
    return model,dict(c=c_ref,r=r_ref["weight"])


def restoration(ref):
    state=torch.load(open_pin(ref),map_location="cpu",weights_only=False)
    model=JointValue()
    model.load_state_dict(state["model"])
    return model.eval()
