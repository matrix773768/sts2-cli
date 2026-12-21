from pathlib import Path
from hashlib import sha256
root=Path(__file__).resolve().parent
files={'GRM-5.md','GRM-5-DISCUSSION.md','START-HERE.md','verify.py',
       'kit/check_pairs.py','kit/test_contract.py','kit/fixture.json','kit/fixture.jsonl'}
seen=set()
for row in (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    h,rel=row.split('  ',1)
    p=(root/rel).resolve()
    if rel not in files or rel in seen or not p.is_relative_to(root) or sha256(p.read_bytes()).hexdigest()!=h:
        raise SystemExit('invalid: '+rel)
    seen.add(rel)
if seen!=files:
    raise SystemExit('incomplete package')
print('PASS',len(seen),'files')
