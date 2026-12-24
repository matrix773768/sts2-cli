"""Python 3.10+. One JSON array of unique ancestor strings per sealed block.
python audit_sample.py roster.json --block pilot01 --salt independently-drawn-audit-salt --bad 3
Use an independent uniform audit salt after locking the roster, before outcomes.
Keep the salt and sample away from the producer. No game RNG is used.
"""
import argparse, hashlib, json, math
from pathlib import Path

def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()

def miss(n, k, bad):
    """Probability that a simple random sample misses all bad ancestors."""
    if any(type(x) is not int for x in (n,k,bad)) or not (0 <= k <= n and 0 <= bad <= n):
        raise ValueError("invalid counts")
    if n-bad < k:
        return 0.0
    return math.prod((n-bad-i)/(n-i) for i in range(k))

def draw(ids, block, salt, denom=32, bad=1):
    if not isinstance(ids,list) or not ids or not all(type(s) is str and s.strip() for s in ids):
        raise ValueError("provide a nonempty JSON array of opaque nonempty strings")
    if len(set(ids)) != len(ids) or type(denom) is not int or denom < 1:
        raise ValueError("duplicate ancestor or invalid denominator")
    if not all(type(s) is str and s.strip() for s in [block,salt]):
        raise ValueError("empty block or audit salt")
    roster = sorted(ids)
    n = len(ids)
    k = (n+denom-1)//denom
    sig = hashlib.sha256(encode(roster)).hexdigest()
    def order(s):
        return hashlib.sha256(encode(["vfast1",sig,block,salt,s])).digest(), s
    chosen = sorted(sorted(roster,key=order)[:k])
    return dict(version="vfast1",block=block,salt=salt,roster_sha256=sig,n=n,k=k,
                denom=denom,random_only=chosen,bad_assumed=bad,
                p_miss_random_only=miss(n,k,bad))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("roster",type=Path)
    p.add_argument("--block",required=True)
    p.add_argument("--salt",required=True)
    p.add_argument("--denom",type=int,default=32)
    p.add_argument("--bad",type=int,default=1)
    a=p.parse_args()
    print(json.dumps(draw(json.loads(a.roster.read_text(encoding='utf-8-sig')),
                         a.block,a.salt,a.denom,a.bad),indent=2,ensure_ascii=True))
