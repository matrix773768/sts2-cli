"""An OS-held range lock survives duplicate launches and releases on process exit."""
from contextlib import contextmanager
import msvcrt
from rl_backend import JOB


@contextmanager
def exclusive(name):
    if not name.isascii() or not name.replace("-", "").isalnum():
        raise ValueError(name)
    folder=JOB/"locks"
    folder.mkdir(exist_ok=True)
    with (folder/(name+".lock")).open("a+b") as lock:
        if lock.tell()==0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as error:
            raise RuntimeError(f"{name} already active") from error
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
