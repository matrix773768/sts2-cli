"""Restart after faults. Keep all completed and failed receipts. Refuse infinite retries."""
from tnenv import *
def count():return len(list((OUT/'south').rglob('*.gz')))
for k in range(1+len(get('south/lock.json')['keys'])*5):
    guard()
    old=count()
    rc=subprocess.call([sys.executable,'-B','-u','-X','utf8',HOME/'south2.py','trials'])
    now=count()
    if not rc:break
    assert now>old,(now,rc)
    path=max((OUT/'south').rglob('*.gz'),key=lambda p:p.stat().st_mtime_ns)
    assert not get(path)['ok'],path
    print('preserved failure',path.name,now,flush=True)
else:raise AssertionError('restart limit')
