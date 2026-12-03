"""Record the bounded experiment clock and optimizer work from immutable curves."""

from datetime import datetime, timezone, timedelta
import json, time
from encode import OUT, DATA


def main():
    start = 1796299200
    end = start + 90 * 60
    sealed = json.loads((OUT / "sealed.json").read_bytes())
    stamp = time.time()

    def local(t):
        return datetime.fromtimestamp(t, timezone(timedelta(hours=8))).isoformat()

    curves = {}
    for p in [
        *sorted(OUT.glob("curve-*.json")),
        *sorted(OUT.glob("pre-draw-feature-*.json")),
        OUT / "raw-input-pilot.json",
    ]:
        row = json.loads(p.read_bytes())["rows"][-1]
        curves[p.stem] = {k: row[k] for k in ("step", "presentations", "seconds")}
    stamps = [p.stat().st_mtime for p in (DATA / "train").glob("*.gz")]
    report = dict(
        budget_minutes=90,
        conservative_start=local(start),
        deadline=local(end),
        trained_and_sealed=local(sealed["epoch"]),
        archive_clock=local(stamp),
        elapsed_minutes_to_archive=(stamp - start) / 60,
        minutes_remaining_at_model_seal=(end - sealed["epoch"]) / 60,
        first_and_last_training_shard_published=[local(min(stamps)), local(max(stamps))],
        opt=curves,
        device="NVIDIA GeForce RTX 4050 Laptop GPU",
        native_search="CPU, 6 concurrent workers; counters and aggregate times in search-stats.json",
    )
    assert stamp < end and end - sealed["epoch"] >= 1200
    (OUT / "compute.json").write_text(json.dumps(report, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
