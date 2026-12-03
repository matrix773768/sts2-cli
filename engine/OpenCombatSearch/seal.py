from runner import *


def main():
    prior = read(REPO / "experiments/m1-rep-12a/sealed.json")
    old_net = assets.verify(prior["models"]["262144"])
    source = {k: assets.entry(assets.verify(v)) for k, v in prior["source"].items()}
    deployments = {}
    curve = read(OUT / "training-curve.json")
    assert curve["rows"][-1]["step"] == 21760
    for tag in ("best", "20736", "21760"):
        p = MODELS / f"cross-{tag}.pt"
        s = torch.load(p, map_location="cpu", weights_only=False)
        deployments[tag] = dict(**assets.entry(p), step=s["step"], dev=s["dev"])
    assert deployments["best"]["step"] == min(curve["rows"], key=lambda r: r["dev"]["rmse"])["step"]
    seal = OUT / "model-seal.json"
    if seal.exists():
        raise FileExistsError(seal)
    write(
        seal,
        dict(
            epoch=time.time(),
            new=deployments,
            old=dict(**assets.entry(old_net), step=20736),
            frozen=source,
            legacy_executable=assets.entry(PINNED),
            model_parameters=curve["parameters"],
            training_fights=262144,
            training_C=862588,
            development_C=12008,
        ),
    )


if __name__ == "__main__":
    main()
