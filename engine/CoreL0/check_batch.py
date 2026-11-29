"""Verify the latest resumable checkpoint against its deployment and a real variable menu."""
import json
from pathlib import Path
import sys
import tempfile
import time

import torch
from train import Network, read_batch

def check(evidence, temp):
    torch.set_num_threads(1)
    update = json.loads((evidence/"runtime.json").read_text())["resume_update"]
    state = torch.load(evidence/"resume.pt", weights_only=True, map_location="cpu")
    model = Network()
    model.load_state_dict(state["model"])
    with tempfile.TemporaryDirectory() as directory:
        restored = Path(directory)/"restored.f32"
        model.export(restored)
        assert restored.read_bytes() == (evidence/f"w{update}.f32").read_bytes()
    start = time.perf_counter()
    data, _ = read_batch(temp/f"train{update}.bin")
    elapsed = time.perf_counter()-start
    items = [min(data,key=lambda x:len(x[2])),max(data,key=lambda x:len(x[2]))]
    with torch.no_grad():
        logits, values = model(items)
        probs = logits.softmax(1)
        assert torch.all(probs[0,len(items[0][2]):] == 0)
        reverse = list(items[1])
        reverse[2] = reverse[2][::-1].copy()
        reordered, value = model([reverse])
        assert torch.allclose(reordered[0], logits[1].flip(0), atol=3e-5)
        assert abs(value.item()-values[1].item()) < 3e-5
    return dict(menu_widths=[len(i[2]) for i in items],parse_gae_s=elapsed,update=update)

if __name__ == "__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:3]))))
