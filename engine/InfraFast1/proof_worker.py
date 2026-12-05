"""Warm reuse of the frozen independent tape executable's existing worker protocol."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from fast1_paths import RAW, REPO


class ProofWorker:
    def __init__(self, p):
        self.p = p
        self.tmp = tempfile.TemporaryDirectory(dir=RAW)
        self.work = Path(self.tmp.name)
        for name in ('capacity.bin','capacity.json'):
            shutil.copyfile(p.native.W/name,self.work/name)
        self.err = (self.work/'stderr').open('wb')
        self.proc = None
        try:
            self.proc = subprocess.Popen([p.AUDIT,'worker',REPO/'experiments',self.work],cwd=REPO,
                env=dict(os.environ,REP6B_OUTSIDE=str(p.native.OUTSIDE)),stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=self.err,creationflags=subprocess.CREATE_NO_WINDOW)
        except BaseException:
            self.close()
            raise

    def simulate(self, jobs, exe):
        if exe!=self.p.AUDIT or any(set(j)!={'seed','native_tape'} for j in jobs):
            raise ValueError('The independent worker accepts only physical tape replay')
        (self.work/'jobs.json').write_bytes(self.p.orjson.dumps(jobs))
        self.proc.stdin.write(b'run\n')
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if line.strip()!=b'done':
            self.err.flush()
            raise RuntimeError((self.work/'stderr').read_text(errors='replace')[-2000:])
        return self.p.orjson.loads((self.work/'episodes.json').read_bytes())

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc.stdout.close()
        self.err.close()
        self.tmp.cleanup()
