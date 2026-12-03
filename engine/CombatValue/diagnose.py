"""Locate the native assertion in the already invalidated panel for interface diagnosis."""

from panel import *

if __name__ == "__main__":
    batch = list(roots("confirm", 512))
    scorer_ = Scorer(262144)

    def check(chunk):
        try:
            run_batch(chunk, scorer_)
        except RuntimeError as e:
            print(str(e), [(j["seed"], j["floor"]) for j, _ in chunk], flush=True)

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(pool.map(check, [batch[i : i + 8] for i in range(0, len(batch), 8)]))
