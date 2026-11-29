"""Run before confirmation. Refuse to replace an existing protocol."""
import hashlib
import json
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
exe=Path(sys.argv[1])
receipt=dict(policy="v2-rust-l03.2",core="e65ce3f68127e6f4ce7741b5121cba5900001180",
             infra="e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61",h5="80ca8165fee768ba4e2b55bfd367ee00df650616",
             weights={name:digest(here.parent/path) for name,path in {"v2":"m1-core5a/evidence/v2.pt","l0":"m1-core-l0/w18.f32"}.items()},
             g2="1077c191586885c49173afe5801849b3ea6a4535425731e27226fe1978abf084",
             sources={p.name:digest(p) for p in here.iterdir() if p.suffix in (".rs",".py") and p.name!="freeze.py"},
             executable=digest(exe),arms=["g2","v2"],dev=list(range(941000,941032)),
             confirm=list(range(947000,947064)),k=8,reevaluation=8,step_cap=2500)
with (here/"evidence/freeze.json").open("x") as f:json.dump(receipt,f,indent=1)

