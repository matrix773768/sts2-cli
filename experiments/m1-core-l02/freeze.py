"""Create the pre-result receipt in a new evidence directory."""
import json
import sys
from pathlib import Path
from actors import E, HERE, PINS, SIX, read, sha

def main():
    receipt = E / "freeze.json"
    if receipt.exists() or any(E.glob("formal-*.gz")):
        raise FileExistsError("existing frozen evaluation")
    sources = {k: sha(HERE / k) for k in ("runs.rs", "actors.py", "l02_campaign.py", "protocol.md")}
    data = dict(core="863b02dea553603395566e74a03ad0511f5a68cd",
                rust="e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61",
                h5="80ca8165fee768ba4e2b55bfd367ee00df650616",
                arms=["infra3b-lightweight", "core-l0-18", "g2-rust-l02.1", "guide-rust-l02.1"],
                weights=PINS | {"guide":read(SIX/"evidence/picked.json")["weight"]},
                portable=sha(SIX/"evidence/public-guide.zip"), sources=sources,
                validation=sha(E/"validation.json"), exe=sha(Path(sys.argv[1])),
                seeds=list(range(934000,934128)))
    receipt.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":
    main()
