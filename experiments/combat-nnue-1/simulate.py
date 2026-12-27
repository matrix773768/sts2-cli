"""Independent artificial starts. Group all descendants of one start before splitting."""

from env1 import *
import subprocess, time, numpy as np, concurrent.futures


def run(loc, exe, j, n, reps):
    seed = 0xA9421 + 131117 * j
    path = loc / f"{j}.dat"
    t = time.monotonic()
    result = subprocess.run(
        [exe, "simulate", str(n), str(seed), path, str(reps)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    write(loc / f"{j}.log", result.stdout)
    result.check_returncode()
    a = np.fromfile(path, "<f4").reshape(-1, 377)
    assert (
        int(result.stdout.split()[2]) == len(a) and np.isfinite(a).all() and (a[:, 2:4] >= 0).all()
    )
    print(j, len(a), result.stdout.decode().strip(), round(time.monotonic() - t, 1), flush=True)
    a[:, 0] += j * n
    return a


if __name__ == "__main__":
    guard()
    loc = OUT / sys.argv[1]
    exe = OUT / sys.argv[2] / "full.exe"
    n, reps = map(int, sys.argv[3:])
    loc.mkdir(exist_ok=False)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        chunks = list(pool.map(lambda j: run(loc, exe, j, n, reps), range(4)))
    a = np.concatenate(chunks)
    ids = a[:, 0].astype("i4") * 3 + a[:, 1].astype("i4")
    assert (np.diff(ids) >= 0).all()
    _, begin, count = np.unique(ids, return_index=True, return_counts=True)
    frac = np.array([split(f"train-synthetic-{i}") for i in range(4 * n)])
    groups = np.stack([begin, count, frac[ids[begin] // 3]], 1)
    # The holdout here is synthetic too. SOLVE-10 remains isolated throughout.
    with (loc / "sim.npz").open("xb") as f:
        np.savez(
            f,
            X=a[:, 20:],
            fee=a[:, 2],
            y=a[:, 3],
            parent=np.concatenate([a[begin, 20:60], a[begin, 4:20]], 1),
            groups=groups,
        )
    write(
        loc / "generator.json",
        dict(
            exe=pin(exe),
            sum=pin(loc / "sim.npz"),
            examples=len(a),
            groups=len(groups),
            starts=4 * n,
            reps=reps,
            salt=0xA9421,
        ),
    )
