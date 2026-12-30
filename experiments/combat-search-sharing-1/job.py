"""Same job object, single writer and guards as DRAW-1. One control file per job."""
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'combat-draw-1/job.py'
body=src.read_text('utf8').replace('from lab import *','from envss import *')
body=body.replace('remaining=None','remaining=remaining()')
exec(compile(body,str(src),'exec'))
