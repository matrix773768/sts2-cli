import hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
lines=(root/'SHA256SUMS').read_text('utf8').splitlines()
for line in lines:
    h,f=line.split('  ',1)
    if hashlib.sha256((root/f).read_bytes()).hexdigest()!=h:raise SystemExit('Mismatch '+f)
print('Verified',len(lines))
