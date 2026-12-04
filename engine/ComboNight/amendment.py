from identity import *
from datetime import timezone,timedelta
p=OUT/"protocol.json";original=read(p);assert original["deadline"]==START+28800
write(OUT/"budget-amendment.json",dict(original_sha=sha(p),old_deadline=original["deadline"],start=START,deadline=END,gate=GATE,minutes=600,
 deadline_local=datetime.fromtimestamp(END,timezone(timedelta(hours=8))).isoformat(),gate_local=datetime.fromtimestamp(GATE,timezone(timedelta(hours=8))).isoformat(),
 old_controller_drained=read(LOG/"complete.json"),resume_from_committed_shards=len(list((DATA/"g1-index/train").glob("*.json"))),quiet=read(OUT/"quiet-envelope.json")))
