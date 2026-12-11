"""Check an interrupted two-minibatch update on attributed, real on-policy samples."""
from io import BytesIO
import torch
from rl_ppo import JOB, ActorCritic, load_batch, evaluate, open_pin, save


def equivalent(a,b):
    if torch.is_tensor(a):
        return torch.equal(a,b)
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(equivalent(v,b[k]) for k,v in a.items())
    if isinstance(a,(list,tuple)):
        return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    return a==b


def restore(state):
    model=ActorCritic()
    model.load_state_dict(state["model"])
    opt=torch.optim.Adam(model.parameters(),lr=.0005)
    opt.load_state_dict(state["optimizer"])
    torch.set_rng_state(state["rng"])
    return model,opt


def step(model,opt,rows):
    indices=torch.randperm(len(rows)).tolist()[:16]
    batch=[rows[i] for i in indices]
    _,v,g,entropy,_,difference,_,old_v=evaluate(model,batch)
    advantage=g-old_v
    advantage=(advantage-advantage.mean())/advantage.std(unbiased=False).clamp_min(1.e-8)
    ratio=difference.exp()
    loss=-torch.minimum(ratio*advantage,ratio.clamp(.8,1.2)*advantage).mean()+.5*(v-g).square().mean()-.001*entropy.mean()
    opt.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
    opt.step()
    return indices


def main():
    torch.set_num_threads(1)
    plan,digest,rows=load_batch("updated-live",0)
    state=torch.load(open_pin(plan["spec"]["checkpoint"]),weights_only=False)
    model,opt=restore(state)
    first=step(model,opt,rows)
    buf=BytesIO()
    torch.save(dict(model=model.state_dict(),optimizer=opt.state_dict(),rng=torch.get_rng_state()),buf)
    next_batch=step(model,opt,rows)
    final_rng=torch.get_rng_state()
    buf.seek(0)
    other,other_opt=restore(torch.load(buf,weights_only=False))
    restored_batch=step(other,other_opt,rows)
    assert restored_batch==next_batch and torch.equal(final_rng,torch.get_rng_state())
    assert equivalent(model.state_dict(),other.state_dict()) and equivalent(opt.state_dict(),other_opt.state_dict())
    save(JOB/"resume-witness.json",dict(parent=plan["spec"]["checkpoint"],experience=digest,rows=len(rows),
        first=first,second=next_batch,exact_weights=True,exact_adam=True,exact_rng=True,production_update=False))


if __name__=="__main__":
    main()
