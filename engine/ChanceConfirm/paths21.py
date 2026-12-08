"""Isolated CHANCE-2.1 identities and research clock."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0,str(HERE.with_name("ChanceFirst")))
from paths2 import ASSET, DOMAINS as OLD_DOMAINS, OUT as PREVIOUS, open_pin, pin, read, save, sha

OUT = REPO/"experiments/m1-rep-18-chance-2.1"
RAW = ASSET/"experiment-logs/rep18-chance-2.1/first"
BUILD = ASSET/"engine-builds/rep18-chance-2.1"
CLOCK = read(OUT/"clock.json")
SPANS = {"online":(4021900000,1152), "single":(4021910000,2304), "pilot":(4021920000,16),
         "act":(4021930000,4096), "safety":(4021940000,192), "late":(4021950000,128),
         "online-extra":(4021960000,896), "safety-act":(4021970000,512), "late-extra":(4021980000,384)}
ROOMS = ("Ordinary","Elite","Boss")
ONLINE_COUNTS = {"Ordinary":1024,"Elite":512,"Boss":512}
SINGLE_COUNTS = {"Ordinary":256,"Elite":128,"Boss":128}
DOSE = 2
MARGIN = 1
SEVERE_STREAK = 32


def cutoff(role):
    return datetime.fromisoformat(CLOCK[role]).timestamp()


def configure():
    import chance_runtime
    chance_runtime.RAW = RAW
    chance_runtime.configure()


def check_domains():
    old = read(PREVIOUS/"isolation.json")
    excluded = {**old["excluded"],**{"chance2-"+k:v for k,v in OLD_DOMAINS.items()}}
    for name,(a,b) in SPANS.items():
        for role,(c,d) in {**SPANS,**excluded}.items():
            if role!=name:
                assert a+b<=c or a>=c+d,(name,role)
    return dict(new=SPANS,excluded=excluded,parent=sha(PREVIOUS/"isolation.json"))
