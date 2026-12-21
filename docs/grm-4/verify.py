"""Run after extracting the package, from any working directory."""
from pathlib import Path
from hashlib import sha256
root=Path(__file__).resolve().parent
seen=set()
for row in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    h,rel=row.split('  ',1)
    path=(root/rel).resolve()
    if not path.is_relative_to(root) or rel in seen or sha256(path.read_bytes()).hexdigest()!=h:
        raise SystemExit('invalid '+rel)
    seen.add(rel)
if seen!={'START-HERE.md','GRM-4.md','GRM-4-DISCUSSION.md','verify.py','starter/micro.py','starter/demo.py','starter/test_micro.py'}:
    raise SystemExit('unexpected manifest')
print('PASS',len(seen),'files')
