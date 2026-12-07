"""Train one shared or twelve independent CombatValue models on the exact same tape."""
from collections import Counter
from time import perf_counter, time
import os
import site
import subprocess
import sys

import numpy as np
import torch

from loop1_fit import CData, model_values, setup, tensorize, write_tensor
from pipeline import Lane, p
from scale_portfolio_stats import Design
from special_portfolio_paths import DOSES, ENCOUNTERS, JB, OUT, RAW, REPO, checked, cutoff, digest, read, save

BATCH = 32
LR = .00035
DECAY = .01
SCALE = 8.
SEED = 154012
SCHEMA = "sts2.rep15.portfolio4a.matched.v1"


def tape(train, rng):
    plan = []
    for _ in range(DOSES[-1]):
        batches = []
        for enc in ENCOUNTERS:
            g,n = (train[enc][k] for k in ("groups","natural"))
            order = rng.permutation(len(g)).tolist()
            gs = [order[i:i+BATCH] for i in range(0,len(order),BATCH)]
            ns = np.array_split(rng.permutation(len(n)),len(gs))
            for idx, natural in zip(gs,ns,strict=True):
                picks = []
                for row in natural:
                    tracks = n[row]["tracks"]
                    j = int(rng.integers(len(tracks)))
                    k = int(rng.integers(len(tracks[j]["ids"])))
                    picks.append([int(row),j,k])
                batches.append(dict(enc=enc, group=idx, natural=picks))
        plan.append([batches[i] for i in rng.permutation(len(batches))])
    return plan


def new(base, device):
    model = p.value().model.to(device)
    model.load_state_dict(base,strict=True)
    assert sum(v.numel() for v in model.parameters()) == 154673
    return model


def optimizer(model):
    return torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=DECAY)


def forward(model, data, g, n):
    v = np.asarray([r["labels"] for r in g],dtype=np.float32)
    gm = v.mean(axis=-1)
    dm = (v[:,0]-v[:,1]).mean(axis=-1)
    device = data["hp"].device
    y = torch.from_numpy(np.concatenate((gm.reshape(-1),np.array([hp for _,hp in n],dtype=np.float32)))).to(device)
    ids = [c for row in g for c in row["ids"]]+[c for c,_ in n]
    h = model_values(model,data,ids,y)
    size = len(g)*2
    return h[:size].reshape(-1,2),y[:size].reshape(-1,2),torch.from_numpy(dm).to(device),h[size:],y[size:]


def losses(model, data, g, n):
    h,t,d,nh,nt = forward(model,data,g,n)
    a = ((h-t)/SCALE).square().mean()
    b = ((h[:,0]-h[:,1]-d)/SCALE).square().mean()
    c = ((nh-nt)/SCALE).square().mean() if n else a.new_zeros(())
    return a,c,b


def picks(data, rows):
    out = []
    for i,j,k in rows:
        v = data["natural"][i]["tracks"][j]
        out.append((v["ids"][k],v["hp"]))
    return out


def run_epoch(plan, datasets, tensors, models, opts, stage):
    stats = {}
    for item in plan:
        enc = item["enc"]
        model = models["all" if stage=="General" else enc]
        opt = opts["all" if stage=="General" else enc]
        data = datasets[enc]
        selected = [data["groups"][i] for i in item["group"]]
        n = picks(data,item["natural"])
        opt.zero_grad(set_to_none=True)
        a,c,b = losses(model,tensors[enc],selected,n)
        total = .75*a+.25*c+b
        total.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True)
        opt.step()
        scalar = [float(v.detach()) for v in (a,c,b,total,norm)]
        v = stats.setdefault(enc,dict(values=[],groups=0,natural=0))
        v["values"].append(scalar)
        v["groups"] += len(selected)
        v["natural"] += len(n)
    return {enc:dict(updates=len(v["values"]), groups=v["groups"], natural=v["natural"],
                     mean=np.mean(v["values"],axis=0).tolist(), max_grad=max(x[-1] for x in v["values"]),
                     clipped=sum(x[-1]>10. for x in v["values"])) for enc,v in stats.items()}


def diagnosis_data(rows,device):
    dev = {}
    for enc in ENCOUNTERS:
        bank = CData()
        r = [v for v in rows if v["encounter"]==enc]
        assert len(r)==4
        examples = [dict(v,ids=[bank.add(c["endpoint"],v["deck"]) for c in v["routes"]]) for v in r]
        dev[enc] = examples,tensorize(bank.tensors(),device)
    return dev


def errors(h, values, ids):
    y = values.mean(axis=-1)
    alive = np.asarray(ids)>=0
    z = (h-y)[alive]
    diff = h[:,0]-h[:,1]
    true = y[:,0]-y[:,1]
    eligible = (true != 0)
    near = eligible & (np.abs(true)<=2)
    return dict(C_RMSE=float(np.sqrt(np.mean(z*z))), C_MAE=float(np.abs(z).mean()), bias=float(z.mean()), C_count=int(alive.sum()),
                CC_RMSE=float(np.sqrt(np.mean((diff-true)**2))), sign=int(((diff*true)>0).sum()), sign_n=int(eligible.sum()),
                near_sign=int(((diff*true>0)&near).sum()), near_n=int(near.sum()))


@torch.inference_mode()
def training_quality(model,data,tensors,nrows):
    g = data["groups"]
    pred = []
    err = []
    for i in range(0,len(g),BATCH):
        h,_,_,_,_ = forward(model,tensors,g[i:i+BATCH],[])
        pred.extend(h.cpu().numpy())
    for i in range(0,len(nrows),BATCH):
        batch = nrows[i:i+BATCH]
        target = tensors["hp"].new_tensor([hp for _,hp in batch])
        err.extend((model_values(model,tensors,[j for j,_ in batch],target)-target).cpu().numpy())
    assert len(err)==len(nrows)
    m = errors(np.asarray(pred),np.asarray([r["labels"] for r in g]),[r["ids"] for r in g])
    return dict(m,N_RMSE=float(np.sqrt(np.mean(np.asarray(err)**2))),N_count=len(err))


@torch.inference_mode()
def diagnose(models, dev, cpu, stage):
    details = []
    cpu_max = 0.
    disagreement = 0
    for enc,(rows,data) in dev.items():
        model = models["all" if stage=="General" else enc]
        cpu.sc.model.load_state_dict({k:v.detach().cpu() for k,v in model.state_dict().items()})
        h,_,_,_,_ = forward(model,data,rows,[])
        for row, gpu in zip(rows,h.cpu().tolist(),strict=True):
            menu = [dict(actions=x["path"],end=x["endpoint"]) for x in row["routes"]]
            cpu.clock = Counter()
            ix, scores = cpu.score(dict(c_menu=menu,deck=row["deck"]))
            cpu_max = max(cpu_max,*(abs(a-b) for a,b in zip(gpu,scores,strict=True)))
            from pipeline import selected
            disagreement += selected(gpu,[m["end"] for m in menu])!=ix
            details.append(dict(id=row["id"],seed=row["seed"],encounter=enc,scores=scores,choice=ix,
                                targets=row["labels"],ids=row["ids"]))
    design = Design(details)
    actual = np.asarray([r["targets"] for r in details],dtype=np.float64)
    choice = np.asarray([r["choice"] for r in details])
    gain = actual[np.arange(len(actual)),choice]-actual[:,0]
    m = errors(np.asarray([r["scores"] for r in details]),actual,[r["ids"] for r in details])
    metrics = dict(m, held_gain=design.summary(gain.mean(axis=1)), changed=int(choice.sum()),
                   rescue=int(((actual[:,0]==0)&(gain>0)).sum()), added=int(((actual[np.arange(len(actual)),choice]==0)&(gain<0)).sum()))
    rooms = {}
    for enc in ENCOUNTERS:
        r = [x for x in details if x["encounter"]==enc]
        rooms[enc] = errors(np.asarray([x["scores"] for x in r]),np.asarray([x["targets"] for x in r]),[x["ids"] for x in r])
    return dict(summary=metrics, encounters=rooms, rows=details, cpu_gpu=dict(max_abs_hp=cpu_max, selection_diff=disagreement))


def interference(model, dev):
    """Use common parameter coordinates and virtual independent AdamW steps."""
    parameters = tuple(model.parameters())
    base = {k:v.detach().clone() for k,v in model.state_dict().items()}
    before = []
    gradients = []
    changes = []
    def objective(enc):
        rows,data = dev[enc]
        a,_,b = losses(model,data,rows,[])
        return .75*a+b
    for enc in ENCOUNTERS:
        value = objective(enc)
        before.append(float(value.detach()))
        g = torch.autograd.grad(value,parameters,allow_unused=True)
        gradients.append(torch.cat([(v if t is None else t).reshape(-1) for t,v in
                                    zip(g,(torch.zeros_like(x) for x in parameters),strict=True)]))
    for enc in ENCOUNTERS:
        model.load_state_dict(base)
        opt = optimizer(model)
        opt.zero_grad(set_to_none=True)
        objective(enc).backward()
        torch.nn.utils.clip_grad_norm_(parameters,10.,error_if_nonfinite=True)
        opt.step()
        with torch.no_grad():
            changes.append([float(objective(other))-value for other,value in zip(ENCOUNTERS,before,strict=True)])
    model.load_state_dict(base)
    model.zero_grad(set_to_none=True)
    stack = torch.stack(gradients)
    lengths = stack.norm(dim=1)
    u = stack / lengths.clamp_min(1e-15).unsqueeze(1)
    cosine = (u@u.T).cpu().numpy()
    upper = cosine[np.triu_indices(len(ENCOUNTERS),1)]
    return dict(encounters=ENCOUNTERS, objective="0.75 G_abs + G_CC, held B32", loss_before=before,
                norm=lengths.cpu().tolist(), cosine=cosine.tolist(), negative_pairs=int((upper<0).sum()),
                trials=len(upper),mean_cosine=float(upper.mean()),other_loss_delta=changes,
                cross_harm=sum(x>0 for i,row in enumerate(changes) for j,x in enumerate(row) if i!=j))


def train():
    t = perf_counter()
    setup()
    audit = read(OUT / "data-audit.json")
    cache = torch.load(checked(audit["cache"])[0],map_location="cpu",weights_only=False)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    source = cache["training"]
    tensors = {enc:tensorize(data["tensors"],device) for enc,data in source.items()}
    dev = diagnosis_data(cache["development"],device)
    rng = np.random.default_rng(SEED)
    work = tape(source,rng)
    ref = cache["teacher"]["policies"][JB]["weight"]
    base = torch.load(checked(ref)[0],map_location="cpu",weights_only=False)["model"]
    identity = dict(schema=SCHEMA, source=audit["cache"], sequence=digest(work), base=ref, batch=BATCH, doses=DOSES)
    save(OUT / "learning-plan.json",dict(identity, batches=work, rng=rng.bit_generator.state,
           settings=dict(scale=SCALE, lr=LR, decay=DECAY, clip=10., device=device, loss=[.75,.25,1.])))
    fixed_n = {enc:[] for enc in ENCOUNTERS}
    exposure = {enc:Counter() for enc in ENCOUNTERS}
    for epoch,batches in enumerate(work):
        for b in batches:
            enc = b["enc"]
            if epoch==0:
                fixed_n[enc].extend(picks(source[enc],b["natural"]))
            exposure[enc].update(tuple(z) for z in b["natural"])
    cpu = Lane("O96","compact")
    outcomes = {}
    interference_points = {}
    initial = new(base,device)
    baseline = diagnose({"all":initial},dev,cpu,"General")
    origin = read(OUT / "data-audit.json")["teacher"]["weight"]
    assert origin==ref
    states = {enc:new(base,device) for enc in ENCOUNTERS}
    direct_origin = diagnose(states,dev,cpu,"Specialist-12")
    assert [(r["scores"],r["choice"]) for r in baseline["rows"]] == [(r["scores"],r["choice"]) for r in direct_origin["rows"]]
    interference_points["0"] = interference(initial,dev)
    save(OUT / "initial-parity.json",dict(weight=ref, models=13, menus=48, exact_CPU=True,
         cpu_gpu_general=baseline["cpu_gpu"], cpu_gpu_special=direct_origin["cpu_gpu"]))
    general = {"all":initial}
    general_opt = {"all":optimizer(initial)}
    independent_opt = {enc:optimizer(m) for enc,m in states.items()}
    models = {"General":general,"Specialist-12":states}
    optimizers = {"General":general_opt,"Specialist-12":independent_opt}
    curves = {k:[] for k in models}
    start = 0
    for dose in reversed(DOSES):
        receipt = OUT / f"dose-{dose:02}.json"
        if not receipt.is_file():
            continue
        point = read(receipt)
        for arm in models:
            for k,m in models[arm].items():
                state = torch.load(checked(point[arm]["training_states"][k])[0],map_location=device,weights_only=False)
                assert state["dose"]==dose and state["arm"]==arm and state["identity"]==digest(identity)
                m.load_state_dict(state["model"])
                optimizers[arm][k].load_state_dict(state["optimizer"])
            curves[arm] = point[arm]["curve"]
        outcomes.update({str(e):read(OUT/f"dose-{e:02}.json") for e in DOSES if e<=dose})
        start = dose
        break
    for epoch in range(start+1,DOSES[-1]+1):
        if time()+120 >= cutoff("fit"):
            break
        for arm in models:
            tick = perf_counter()
            stats = run_epoch(work[epoch-1],source,tensors,models[arm],optimizers[arm],arm)
            curves[arm].append(dict(epoch=epoch,encounters=stats,elapsed=perf_counter()-tick))
        compare = [curves[k][-1]["encounters"] for k in models]
        assert all(all(compare[0][enc][x]==compare[1][enc][x] for x in ("updates","groups","natural")) for enc in ENCOUNTERS)
        if epoch not in DOSES:
            continue
        point = {}
        for arm, fit in models.items():
            quality = {enc:training_quality(fit["all" if arm=="General" else enc],source[enc],tensors[enc],fixed_n[enc]) for enc in ENCOUNTERS}
            check = diagnose(fit,dev,cpu,arm)
            pins = {}
            deployment = {}
            for key,m in fit.items():
                weights = {k:v.detach().cpu() for k,v in m.state_dict().items()}
                assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in weights.values())
                pins[key] = write_tensor(RAW / "weights" / arm / key / f"dose-{epoch:02}.pt",
                                          dict(model=weights,optimizer=optimizers[arm][key].state_dict(), dose=epoch,
                                               schema=SCHEMA,identity=digest(identity),arm=arm,
                                               sampler=rng.bit_generator.state,sequence=digest(work),torch_rng=torch.get_rng_state()))
                deployment[key] = write_tensor(RAW / "weights" / arm / key / f"value-{epoch:02}.pt",
                                               dict(model=weights, schema=SCHEMA, dose=epoch, arm=arm, encounter=key))
            point[arm] = dict(weights=deployment, training_states=pins, training=quality, development=check, curve=curves[arm].copy())
        save(OUT / f"dose-{epoch:02}.json",point)
        outcomes[str(epoch)] = point
        print("4A matched dose",epoch,"device",device,flush=True)
    if "8" in outcomes:
        interference_points["8"] = interference(initial,dev)
    save(OUT / "fit-index.json",dict(doses=list(outcomes),baseline=baseline,elapsed=perf_counter()-t,device=device,
         interference=interference_points,natural_schedule={enc:dict(unique=len(v),presentations=sum(v.values())) for enc,v in exposure.items()},
         gpu_peak_mb=torch.cuda.max_memory_allocated()/2**20 if device=="cuda" else None))


def launch():
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
    other = REPO.parent / "rep3e-build/venv/Scripts/python.exe"
    if not torch.cuda.is_available() and other.is_file() and "--fit-inner" not in sys.argv:
        env = dict(os.environ,TEMP2B_COMPAT_SITE=site.getsitepackages()[-1])
        raise SystemExit(subprocess.run([str(other),"-X","utf8",__file__,"--fit-inner"],env=env,cwd=REPO).returncode)
    train()


if __name__ == "__main__":
    launch()
