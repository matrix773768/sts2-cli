import json,os,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"BossCourse"))
import common
from common import assets,REPO,read,write,digest
from events import EVENT_BUILD,EVENT_EXE
name=os.environ.get("REP9B1_P0_RUN","rep9b1-p0-v1")
if not name.startswith("rep9b1-p0-") or Path(name).name!=name:raise ValueError("invalid diagnostic run name")
OUT=assets.resolve("experiment-logs/"+name)
BUILD=assets.resolve("engine-builds/"+name)
EXE=BUILD/"target/release/rep4a1.exe"
OUT.mkdir(parents=True,exist_ok=True)
def save(name,obj):
    (OUT/(name+".json")).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding="utf8")
