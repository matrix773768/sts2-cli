"""Open the strict public launcher in a clean child process (local engineering only)."""
from pathlib import Path
import sys,os,subprocess
def call(*args):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONPATH='',MKL_NUM_THREADS='1',
        OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    job=Path(__file__).resolve().with_name('job.py')
    return subprocess.call([sys.executable,'-B','-u','-X','utf8',str(job),'recover',*args],cwd=job.parent,env=env)
if __name__=='__main__':sys.exit(call(*sys.argv[1:]))
