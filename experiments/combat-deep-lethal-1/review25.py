"""Time the independent process, including interpreter boot."""
import sys,subprocess,time,json
from pathlib import Path
here=Path(__file__).resolve().parent
w=next(x for x in here.parents if (x/'sts2-rep').is_dir())
base=w/'sts2-assets/experiment-logs/combat-deep-lethal-1/run01'
if __name__=='__main__':
    kind,tag=sys.argv[1:]
    assert kind in ('plan','full','whole')and tag.isalnum()
    args=['wholecheck25.py',tag]if kind=='whole'else ['cold_lethal.py',kind,tag]
    now=time.monotonic()
    subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=here,check=True)
    elapsed=time.monotonic()-now
    f=base/tag/'cold_wall.json'
    if not f.exists()and not (base/'closed.json').exists():
        with f.open('x')as file:json.dump(dict(seconds=elapsed,entry=args),file)
    print(kind,tag,'cold s',round(elapsed,3))
