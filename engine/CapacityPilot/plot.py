"""Plot measured optimization curves with the existing TEMP-NIGHT renderer."""
import sys

from capacity_paths import HERE, OUT, read

sys.path.append(str(HERE.parent/"TemporalNight"))
from figures import picture


def main():
    configs = ("A","B","C")
    arms = ("W40","W160","W160-DEPTH","W256")
    early = (1,2,4,8,16)
    full = (0,128,256,512,768,1024)

    def points(arm, cfg, metric, marks=None):
        rows = read(OUT/"optimization"/f"{arm}-{cfg}.json")["curve"]
        return [(p["step"],p[metric]) for p in rows if marks is None or p["step"] in marks]

    plots = [
        (f"{arm}  |  Single update prediction shift (HP RMS)  |  First 16 steps", early,
         [(cfg,points(arm,cfg,"single_update_HP",early)) for cfg in configs])
        for arm in ("W40","W256")
    ]
    for metric,title in (
        ("cumulative_HP","Cumulative prediction shift (HP RMS)"),
        ("cumulative_group_delta_HP","Cumulative same-root value-difference shift (HP RMS)"),
    ):
        plots.append((f"Configuration B  |  {title}  |  Optimizer step",full,
                      [(arm,points(arm,"B",metric)) for arm in arms]))
    picture("CAPACITY-0  |  Matched TEMP-2B optimizer diagnostics",plots,OUT/"optimizer-curves.png")


if __name__=="__main__":
    main()
