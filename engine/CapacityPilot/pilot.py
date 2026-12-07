"""Run the CAPACITY-0 stages under launch.py's Windows Job."""
from argparse import ArgumentParser
import platform
import sys
from time import time

import torch

from capacity_paths import OUT, RAW, REPO, BASE, cutoff, read, save, sha
from data import open_corpus, prove_pack
from model import ARMS, initialize, old_weights
from optimize import bench, bf16_acceptance, cold_replay, microbatch_proof, optimize, settings
from sampling import Sampler


def main():
    cli = ArgumentParser()
    cli.add_argument("stage", choices=("train", "cpu", "bf16", "fixed", "native", "conditional",
                                       "development", "batch", "replay"))
    opts = cli.parse_args()
    if time() >= cutoff("research_stop"):
        raise TimeoutError("Research allocation closed")
    RAW.mkdir(parents=True, exist_ok=True)
    settings()
    if opts.stage in ("fixed", "native", "conditional", "development", "batch"):
        if opts.stage == "fixed":
            from deploy import fixed
            fixed()
        elif opts.stage == "native":
            from deploy import native
            native()
        elif opts.stage == "conditional":
            from conditional import run
            run()
        elif opts.stage == "development":
            from development import run
            run()
        else:
            from deploy import gpu_batch
            gpu_batch()
        return
    old, pin = old_weights()
    if opts.stage == "train" and not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    if opts.stage == "train":
        gate = read(OUT/"fixed-menus.json")
        if "cuda-fp32" not in gate["results"]:
            raise ValueError("CUDA FP32 initialization acceptance is required")
    device = "cpu" if opts.stage == "cpu" else "cuda"
    cache, ident = open_corpus()
    if opts.stage == "replay":
        cold_replay(cache)
        return
    if opts.stage == "train":
        env = dict(base=BASE, platform=platform.platform(), cpu=platform.processor(), python=sys.version,
                   torch=torch.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(),
                   gpu_total_B=torch.cuda.get_device_properties(0).total_memory,
                   acceptance_contract=sha(OUT/"acceptance-contract.json"), old_c=pin)
        save(OUT/"environment.json", env)
        ident["verification"] = prove_pack(cache, Sampler(cache))
        save(OUT/"corpus.json", ident)
        trained = {arm: initialize(old, arm)[1] for arm in ARMS}
        save(OUT/"migration.json", dict(old_c=pin, arms=trained))
        batch = Sampler(cache).next()
        net = initialize(old,"W40",torch.float64)[0]
        save(OUT/"loss-proof.json", microbatch_proof(net, cache, batch))
    if opts.stage != "bf16":
        measured = bench(cache, old, device)
    if opts.stage == "cpu":
        return
    contract = read(OUT/"acceptance-contract.json")
    if opts.stage == "bf16":
        if not torch.cuda.is_bf16_supported():
            raise RuntimeError("Native BF16 unavailable")
        bf16_acceptance(cache, old)
        optimize(cache, old, device, contract["diagnostic_dose"], mixed=True)
        return
    rough = sum(1/measured["arms"][arm]["updates_per_s"] for arm in ("W40","W256")*3+("W160","W160-DEPTH"))
    target = contract["diagnostic_dose"]
    dose = target if time()+2*rough*target+60 < cutoff("train_stop") else contract["common_short_dose"]
    if time()+2*rough*dose+20 >= cutoff("train_stop"):
        raise TimeoutError("Matched short dose would exceed training stop")
    optimize(cache, old, device, dose)


if __name__ == "__main__":
    main()
