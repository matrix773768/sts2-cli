import gzip
import hashlib
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
CORE=HERE.parents[1]
BUILD=CORE.parent/"core-d11-build"
E=Path(os.environ.get("D11_OUTPUT",HERE/"evidence")).resolve()
MECH=CORE/"engine/EnemyMechanics"
D1=HERE.parent/"m1-core-d1"
sys.path.insert(0,str(D1))
import data as previous
PIN="e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61"
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open(encoding="utf8")) as f:return json.load(f)
def save(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    with (gzip.open(path,"xt",compresslevel=3) if path.suffix==".gz" else path.open("x",encoding="utf8")) as f:
        json.dump(obj,f,separators=(",",":"),allow_nan=False)
B="CORPSE_SLUGS_NORMAL OVERGROWTH_CRAWLERS NIBBITS_NORMAL SEAPUNK_NORMAL TUNNELER_NORMAL EXOSKELETONS_NORMAL SCROLLS_OF_BITING_NORMAL CONSTRUCT_MENAGERIE_NORMAL".split()
C="INKLETS_NORMAL FOGMOG_NORMAL BYRDONIS_ELITE SEWER_CLAM_NORMAL TERROR_EEL_ELITE MYTES_NORMAL SPINY_TOAD_NORMAL ENTOMANCER_ELITE OWL_MAGISTRATE_NORMAL GLOBE_HEAD_NORMAL".split()
A="""SHRINKER_BEETLE_WEAK FUZZY_WURM_CRAWLER_WEAK NIBBITS_WEAK CUBEX_CONSTRUCT_NORMAL FLYCONID_NORMAL MAWLER_NORMAL BYGONE_EFFIGY_ELITE CEREMONIAL_BEAST_BOSS THE_KIN_BOSS
CORPSE_SLUGS_WEAK SEAPUNK_WEAK SLUDGE_SPINNER_WEAK TOADPOLES_WEAK CULTISTS_NORMAL FOSSIL_STALKER_NORMAL PUNCH_CONSTRUCT_NORMAL PHANTASMAL_GARDENERS_ELITE SOUL_FYSH_BOSS WATERFALL_GIANT_BOSS
TUNNELER_WEAK CHOMPERS_NORMAL EXOSKELETONS_WEAK BOWLBUGS_NORMAL HUNTER_KILLER_NORMAL OVICOPTER_NORMAL SLUMBERING_BEETLE_NORMAL DECIMILLIPEDE_ELITE KNOWLEDGE_DEMON_BOSS
SCROLLS_OF_BITING_WEAK AXEBOTS_NORMAL FROG_KNIGHT_NORMAL SLIMED_BERSERKER_NORMAL THE_LOST_AND_FORGOTTEN_NORMAL MECHA_KNIGHT_ELITE TEST_SUBJECT_BOSS""".split()
DOMAINS=dict(A=A,B=B,C=C)
def registry():
    reg={}
    import re
    for path in (BUILD/"crates/sts2-content/src/encounters").glob("act*.rs"):
        act=int(path.stem[3]);variant=path.stem.split("_")[1].upper()
        for key in re.findall(r'\bid: "(\w+)"',path.read_text(encoding="utf8")):reg[key]=(act,variant)
    return reg
