"""Isolated run identity and absolute cutoffs for PORTFOLIO-4A."""
from datetime import datetime

from night_portfolio_paths import ASSET, HERE, JB, NAMES, OUT as NIGHT, REPO, checked, digest, pin, read, save

OUT = REPO / "experiments/m1-rep-15-portfolio-4a"
RAW = ASSET / "experiment-logs/rep15-portfolio-4a/first"
CLOCK = read(OUT / "clock.json")
ELITE = ("BYRDONIS_ELITE", "BYGONE_EFFIGY_ELITE", "PHANTASMAL_GARDENERS_ELITE",
         "PHROG_PARASITE_ELITE", "SKULKING_COLONY_ELITE", "TERROR_EEL_ELITE")
BOSS = ("WATERFALL_GIANT_BOSS", "LAGAVULIN_MATRIARCH_BOSS", "VANTOM_BOSS", "THE_KIN_BOSS",
        "SOUL_FYSH_BOSS", "CEREMONIAL_BEAST_BOSS")
ENCOUNTERS = ELITE + BOSS
DOSES = (1, 2, 4, 8)


def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
