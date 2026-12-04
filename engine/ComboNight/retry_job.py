"""Keep an immutable failed attempt and publish a logical completion only after the exact retry finishes."""
from identity import *
import re,subprocess
tag,attempt=sys.argv[1:]
assert re.fullmatch(r"q-[a-z0-9-]+",tag) and re.fullmatch(r"[0-9]+",attempt)
q=LOG/"queue-quiet";path=q/(tag+".done");spec=read(q/(tag+".json"))
preserved=LOG/"failed-attempts"/tag/(attempt+".json")
if not preserved.exists():
    old=read(path);assert old["exit"]!=0 and old["argv"]==spec["argv"]
    preserved.parent.mkdir(exist_ok=True,parents=True)
    sharing_retry(os.rename,path,preserved)
else:assert not path.exists()
start=time.time()
print("retry original command after preserving failure",tag,attempt,flush=True)
code=subprocess.call(spec["argv"],cwd=WORK)
write(path,dict(role=spec["role"],argv=spec["argv"],start=start,end=time.time(),exit=code,reason="logical completion of preserved retry",
                actual_retry_tag=sys.argv[1]+"-r"+str(int(attempt)+1),previous_failure=preserved.relative_to(LOG).as_posix()))
sys.exit(code)
