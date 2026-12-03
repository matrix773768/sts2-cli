from collect import *

if __name__ == "__main__":
    score = scorer()
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(
            pool.map(
                lambda seed: produce("confirm2", seed, 8, score), range(4230000000, 4230000512, 8)
            )
        )
