"""Launch a TEMP-1 study stage in the existing deadline and Windows Job guard."""
import sys

from temp_paths import HERE, OUT, RAW
import guard

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in {"coverage", "validate", "performance"}:
        raise SystemExit("use coverage, validate, or performance")
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    module = "temporal_coverage" if sys.argv[1] == "coverage" else sys.argv[1]
    raise SystemExit(guard.supervise(module, sys.argv[2:]))
