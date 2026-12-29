"""Import in a clean, dedicated research process. No access to scored fights.
The caller owns an authorized new output directory and the trusted physical entry.
"""
from contextlib import contextmanager,closing
import host10 as live
from local10 import OUT,HOME,LOG,read,digest,watch
LOCK='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
@contextmanager
def controller(work):
    """Return a play(entry) callable using the immutable confirm1 policy."""
    assert __debug__ and work==work.resolve() and LOG in work.parents and not work.exists()
    assert work!=OUT.parent and (OUT.parent not in work.parents or work.parent==OUT/'smoke')
    assert all(not (d/'closed.json').exists() for d in work.parents if d!=LOG and LOG in d.parents)
    assert digest(OUT/'freeze.json')==LOCK
    f=read(OUT/'freeze.json');pins=f['binds']
    assert all(digest(HOME/k)==v for k,v in pins['files'].items())
    assert live.binary(f['tag'])==pins['exe'] and live.math8.inputs()==pins['assets']
    def check():
        s=watch()
        assert s['ac']==1 and s['ram']>=4e9 and s['free']>75e9
        assert not (work/'hold').exists() and not (work/'closed.json').exists()
    check();work.mkdir(parents=True)
    original=live.OUT
    try:
        live.OUT=work
        with closing(live.Host(f['tag'])) as host:
            def play(entry):
                check()
                return host.play(entry,f['cfg'])
            yield play
    finally:live.OUT=original
