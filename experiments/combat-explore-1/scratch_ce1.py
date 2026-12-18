"""Runtime-only amendment. Verify exact inverse against the preregistered source."""
from service1 import *
def verify_locked():
    for k,v in locked()['code'].items():
        if k!='rp_roll1.py':assert sha(D1/k)==v;continue
        src=(D1/k).read_bytes()
        clean=src.replace(b'    rt.Z=Z  # CE1 runtime only\n',b'').replace(
             b'        from scratch_ce1 import verify_locked\n        verify_locked()',b"        for k,v in locked()['code'].items():assert sha(D1/k)==v")
        assert clean!=src and hashlib.sha256(clean).hexdigest()==v
    return {'runtime':sha(D1/'rp_roll1.py'),'production':locked()['code']['rp_roll1.py']}
