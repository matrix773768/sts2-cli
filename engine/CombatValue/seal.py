"""Seal all dev-selected scalar weights and the accepted binaries before reading confirmation labels."""

from panel import *


def main():
    accepted = json.loads((OUT / "acceptance-full.json").read_bytes())
    assert (
        assets.verify(accepted["engine"]) == SEARCH and assets.verify(accepted["collector"]) == EXE
    )
    models = {}
    for n in (4096, 16384, 65536, 262144):
        curve = json.loads((OUT / f"curve-{n}.json").read_bytes())
        best = min(curve["rows"], key=lambda r: r["dev"]["rmse"])
        path = assets.resolve(f"checkpoints/rep12a-v1/n{n}.pt")
        state = torch.load(path, map_location="cpu", weights_only=False)
        assert state["step"] == best["step"] and state["initial"] == curve["initial"]
        models[n] = dict(
            **assets.entry(path),
            step=best["step"],
            dev=best["dev"],
            updates=curve["rows"][-1]["step"],
            weights=sum(v.numel() for v in state["model"].values()),
        )
    path = OUT / "sealed.json"
    if path.exists():
        raise FileExistsError(path)
    value.save(
        path,
        dict(
            epoch=time.time(),
            models=models,
            engine=accepted["engine"],
            collector=accepted["collector"],
            source=accepted["frozen"],
            primary_worlds=256,
            secondary_worlds=256,
        ),
    )


if __name__ == "__main__":
    main()
