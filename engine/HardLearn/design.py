"""Registered comparisons and fixed sample schedules."""
import os

from learn_paths import CONFIRM_HARD,CONFIRM_NATURAL,FAST,HARD,MARKS,OUT,PINS,RUN,TRAIN,pinned,read,seal,sha

BASE="4e7242d"
RNG=12082
TOTAL=8192
RATINGS=(512,2048,4096,8192)
SCREEN_PER_ROOM=128
LR=.00035


def protocol():
    historical={name:read(HARD/f"battle-{name}.json")["definition"]
                for name in ("A32","O64","O96","V16384","V65536")}
    for name in ("V16384","V65536"):
        pinned(historical[name]["weight"])
    pinned(PINS["value"])
    timing=dict(start="2026-12-05T14:20:25+08:00",research_end="2026-12-05T15:35:25+08:00",
                stop="2026-12-05T15:50:25+08:00") if RUN=="first" else dict(
                    start=os.environ["LEARN_START"],research_end=os.environ["LEARN_RESEARCH_END"],
                    stop=os.environ["LEARN_HARD_END"])
    return seal(OUT/"protocol.json",dict(base=BASE,checkpoints=list(MARKS[:6]),optional_extensions=list(MARKS[6:]),
       old_C=PINS["value"],parameters=154673,learning=dict(batch=160,Elite=80,Boss=80,uniform="C with replacement in each room",
          objective="MSE for H(c)-H_T",optimizer="AdamW",lr=LR,weight_decay=.01,clip_grad=10.,sampler=RNG,device="CPU FP32"),
       teachers={"A":"A32","B":"O96"},historical=historical,compact=read(FAST/"build-compact.json"),
       **timing,
       train_source=list(TRAIN),independent_sources={"Hard":list(CONFIRM_HARD),"Natural":list(CONFIRM_NATURAL)},
       dev={"Hard":sha(HARD/"panel.json"),"Natural":sha(HARD/"natural-panel.json")},
       screening=dict(steps=list(RATINGS),per_room=SCREEN_PER_ROOM,
         draw="first 128 entries of each independent hash-ranked 12I Hard stratum",
         selection="max balanced Hard HP gain among checkpoints with positive gain and rescued >= new deaths; ties earlier; original if none",
         full="evaluate selected actual A32 deploy on whole 12I Hard and Natural; selected J-B also at O96",
         extension="both Hard screen 8192 > 4096 > 2048 by at least 0.05 HP per interval, death constraint, and both teacher-dev Hard RMSE improve; time must permit"),
       confirm=dict(eligibility="full Hard gain >= 0.25, cluster 95% lower > 0, rescue >= new deaths, Natural Ordinary mean >= -0.25",
         hard_quota=256,natural_worlds=64,primary="per deployed arm vs its frozen-budget baseline",
         success="Hard cluster lower > 0 and rescue >= new deaths; report Natural Ordinary mean and interval separately",
         bootstrap=3000)))
