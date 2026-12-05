"""Launch TEMP-1.1 checks in the reused absolute-deadline Windows Job."""
import sys

from revision_paths import HERE, OUT, RAW
import guard

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "verify_revision":
        raise SystemExit("use verify_revision")
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(sys.argv[1], sys.argv[2:]))
