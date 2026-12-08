"""Run workers within the existing Windows Job with an absolute hard stop."""
import os
import sys

from chance_paths import CLOCK, HERE, OUT, RAW
import guard

if __name__ == "__main__":
    assert sys.argv[1] in {"chance_build", "chance_run", "chance_pilot", "chance_panel",
                           "chance_witness", "chance_random", "chance_pins", "online_build", "chance_online", "chance_cost", "chance_extend"}
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    os.environ["FAST1_DEADLINE"] = CLOCK["hard"]
    raise SystemExit(guard.supervise(sys.argv[1], sys.argv[2:]))
