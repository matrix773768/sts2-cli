"""Train one shared OV64 using only the locked train and development partitions."""
from datetime import datetime
from time import perf_counter, time
import os

import torch

from ov_paths import HERE, OUT, POLICY, WEIGHTS, deadline, lineage, pin, read, save, sha
from ov_model import OV64, TASKS, Panel, metric, objective

CONFIG = dict(seed=2026120802, batch=128, lr=.00035, late_lr=.0001, reduce_after=16384,
              updates=32768, interval=1024, min_steps=8192, patience=8192, minimum_improvement=.002,
              decay=.01, clip=2., precision="FP32, TF32 off", model="OV64",
              selection="joint mean dev loss, strict minimum then earliest",
              sampler="uniform source world, uniform visited decision within world", weights=[1]*6)


def at(path, ckpt):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".writing")
    torch.save(ckpt, temporary)
    os.replace(temporary, path)


def cuda_ready():
    assert torch.cuda.is_available()
    torch.manual_seed(CONFIG["seed"])
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False


def describe(sums, counts):
    by_task = metric(sums, counts).cpu().tolist()
    return dict(joint=sum(by_task) / len(by_task), tasks=dict(zip(TASKS, by_task, strict=True)),
                counts=dict(zip(TASKS, counts.cpu().tolist(), strict=True)))


@torch.inference_mode()
def assess(model, panel, indices):
    model.eval()
    sums = torch.zeros(len(TASKS), device=panel.device)
    counts = torch.zeros_like(sums)
    for ix in indices.split(512):
        a, b = objective(model(*panel.inputs(ix)), panel.targets(ix))
        sums += a
        counts += b
    assert bool((counts > 0).all())
    return describe(sums, counts)


class Sampler:
    def __init__(self, panel):
        device = panel.device
        self.random = torch.Generator(device=device).manual_seed(CONFIG["seed"] + 1)
        ids = panel.data["world_id"]
        self.order = ids.argsort(stable=True)
        self.counts = ids[self.order].unique_consecutive(return_counts=True)[1]
        self.offsets = self.counts.cumsum(0) - self.counts
        self.device = device

    def pick(self, batch):
        group = torch.randint(len(self.counts), (batch,), device=self.device, generator=self.random)
        u = torch.rand(batch, device=self.device, generator=self.random)
        return self.order[self.offsets[group] + (u*self.counts[group]).long()]


def go():
    utc_start = datetime.now().astimezone().isoformat()
    start = perf_counter()
    cuda_ready()
    device = "cuda"
    freeze_path = OUT / "training-freeze.json"
    assert not (OUT / "model-sealed.json").exists()
    protocols = {f: sha(HERE / f) for f in ("ov_model.py", "ov_features.py", "ov_labels.py", "ov_train.py")}
    panel_pins = {k: sha(OUT / f"labels-{k}.json") for k in ("train", "dev")}
    freeze = dict(config=CONFIG, inputs=protocols, panels=panel_pins,
                  production=sha(OUT / "production-freeze.json"), policy=sha(POLICY), bv64=lineage()["bv64"])
    if freeze_path.exists():
        assert read(freeze_path) == freeze
    else:
        save(freeze_path, freeze)
    train, develop = (Panel(k, device) for k in ("train", "dev"))
    assert not set(train.data["world_id"].unique().tolist()) & set(develop.data["world_id"].unique().tolist())
    sampler = Sampler(train)
    train_probe = sampler.pick(min(train.rows, 8192))
    dev = torch.arange(develop.rows, device=device)
    model = OV64(train.build_dim).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=CONFIG["lr"], weight_decay=CONFIG["decay"], foreach=True)
    latest_file = OUT / "training-progress.json"
    history = []
    best, last, stable_at, stable_score = None, 0, 0, float("inf")
    if latest_file.exists():
        prior = read(latest_file)
        resume = torch.load(WEIGHTS / f"step-{prior['latest']:05}.pt", map_location=device, weights_only=True)
        assert resume["freeze"] == sha(freeze_path)
        model.load_state_dict(resume["weights"])
        optimizer.load_state_dict(resume["optimizer"])
        sampler.random.set_state(resume["sampling"].cpu())
        torch.set_rng_state(resume["random"].cpu())
        torch.cuda.set_rng_state(resume["cuda"].cpu())
        last = prior["latest"]
        history, best = prior["history"], prior["best"]
        stable_at, stable_score = prior["stable_at"], prior["stable_score"]

    progress = dict(parameters=sum(p.numel() for p in model.parameters()), start=utc_start,
                    train_rows=train.rows, dev_rows=develop.rows, device=torch.cuda.get_device_name(),
                    fit_setup_s=perf_counter() - start)
    if not history:
        history.append(dict(step=0, train=assess(model, train, train_probe), dev=assess(model, develop, dev),
                            seconds=0., grad=dict(clip_rate=0., mean=0., max=0.)))
    stop = "maximum_updates"
    interval = CONFIG["interval"]
    fit = perf_counter()
    for end in range(last + interval, CONFIG["updates"] + 1, interval):
        if time() >= deadline("train") and last > 0:
            stop = "training_deadline"
            break
        before = perf_counter()
        grad_norms = []
        model.train()
        for group in optimizer.param_groups:
            group["lr"] = CONFIG["lr"] if last < CONFIG["reduce_after"] else CONFIG["late_lr"]
        for step in range(last + 1, end + 1):
            ix = sampler.pick(CONFIG["batch"])
            optimizer.zero_grad(set_to_none=True)
            parts = objective(model(*train.inputs(ix)), train.targets(ix))
            loss = metric(*parts).mean()
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), CONFIG["clip"], foreach=True)
            grad_norms.append(norm.detach())
            optimizer.step()
        norms = torch.stack(grad_norms).cpu()
        assert torch.isfinite(norms).all(), f"nonfinite gradient at interval ending {end}"
        actual_s = perf_counter() - before
        entry = dict(step=end, train=assess(model, train, train_probe), dev=assess(model, develop, dev),
                     seconds=actual_s, update_per_s=interval/actual_s, fit_elapsed_s=perf_counter()-fit,
                     grad=dict(clip_rate=float((norms > CONFIG["clip"]).float().mean()),
                               mean=float(norms.mean()), max=float(norms.max())))
        history.append(entry)
        current = entry["dev"]["joint"]
        if current < stable_score - CONFIG["minimum_improvement"]:
            stable_at, stable_score = end, current
        if best is None or current < best["value"]:
            best = dict(step=end, value=current)
        state = dict(step=end, weights=model.state_dict(), freeze=sha(freeze_path))
        checkpoint = WEIGHTS / f"step-{end:05}.pt"
        at(checkpoint, state | dict(optimizer=optimizer.state_dict(), sampling=sampler.random.get_state(),
           random=torch.get_rng_state(), cuda=torch.cuda.get_rng_state()))
        if end == best["step"]:
            at(WEIGHTS / f"best-{end:05}.pt", state)
        last = end
        save(latest_file, progress | dict(history=history, best=best, latest=last, latest_state=pin(checkpoint),
                                        stable_at=stable_at, stable_score=stable_score))
        print(end, entry["train"]["joint"], current, entry["grad"], entry["update_per_s"], flush=True)
        if end >= CONFIG["min_steps"] and end - stable_at >= CONFIG["patience"]:
            stop = "frozen_development_plateau"
            break

    stop_time = datetime.now().astimezone().isoformat()
    assert best and last
    seal = dict(stop=stop, started=utc_start, sealed=stop_time, best_step=best["step"], latest_step=last,
                best=pin(WEIGHTS / f"best-{best['step']:05}.pt"), latest=pin(WEIGHTS / f"step-{last:05}.pt"),
                freeze=sha(freeze_path), policy=sha(POLICY), wall_s=perf_counter()-start,
                fitting_s=sum(r["seconds"] for r in history), confirmation_read_before_seal=False)
    save(OUT / "model-sealed.json", seal)
    print(seal, flush=True)


if __name__ == "__main__":
    go()
