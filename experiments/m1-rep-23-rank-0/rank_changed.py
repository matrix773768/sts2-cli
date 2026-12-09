"""Decompose sealed fixed-menu gains into frequency and gain when changing B-XL's choice."""
from argparse import ArgumentParser

import numpy as np

from rank_job import ROOT, output, pin, read, save
from rank_inventory import read_gzip
from rank_eval import sample_interval
from rank_model import ARMS, CONDITIONS


def analyze(evaluation):
    contents = read(evaluation)
    assert contents["role"] in ("dev", "confirm")
    rows = read_gzip(contents["details"])
    seeds = np.asarray([r["seed"] for r in rows])
    bxl = np.asarray([r["bxl"] for r in rows])
    y = np.asarray([r["y_by_fold"] for r in rows])
    indices = np.arange(len(rows))
    result = {}
    for arm in ARMS:
        choices = np.asarray([r["choices"][arm] for r in rows])
        assert (choices[:, 0, 2] == choices[:, 1, 2]).all()
        choice = choices[:, 0, 2]
        changed = choice != bxl
        gain = (y[indices, :, :, choice] - y[indices, :, :, bxl]).mean(1)
        documented = contents["methods"][arm]["groups"]["all"]["M"]["gain_vs_bxl"]["mean"]
        assert abs(gain[:, 2].mean()-documented)<2e-6
        result[arm] = dict(total=len(rows), changed=int(changed.sum()), change_rate=float(changed.mean()),
                           mean_all=float(gain[:, 2].mean()),
                           changed_mean={cond: sample_interval(gain[changed, axis], seeds[changed], 232306+axis)
                                         for axis, cond in enumerate(CONDITIONS)})
    return contents["weight_seal"], dict(evaluation=pin(evaluation), arms=result)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("dev")
    parser.add_argument("confirm")
    args = parser.parse_args()
    dev_seal, dev = analyze(ROOT/args.dev/"result.json")
    confirm_seal, confirm = analyze(ROOT/args.confirm/"result.json")
    assert dev_seal == confirm_seal
    save(output()/"result.json", dict(weight_seal=dev_seal, dev=dev, confirm=confirm,
         choice="full-HP M readout", interval_unit="ancestor", description="descriptive post-seal decomposition"))
    for panel, data in (("dev", dev), ("confirm", confirm)):
        d = data["arms"]["Delta"]
        print(panel, "Delta", d["changed"], d["total"], d["changed_mean"]["M"], flush=True)


if __name__ == "__main__":
    main()
