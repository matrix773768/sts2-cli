"""Verify the original handoff package. No experiment is launched."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
rows = (root / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
expected = {'START-HERE.md','GRM-RESEARCH-1.md','HISTORY.md','DIRECTIONS.md','EVALUATION.md','verify.py'}
entries = [line.split('  ',1) for line in rows]
if len(entries)!=len(expected) or {name for _,name in entries}!=expected:
    raise SystemExit('Unexpected manifest')
for digest, name in entries:
    if sha256((root/name).read_bytes()).hexdigest()!=digest:
        raise SystemExit('Mismatch: '+name)
print('OK: 6 files. No experiments launched.')
