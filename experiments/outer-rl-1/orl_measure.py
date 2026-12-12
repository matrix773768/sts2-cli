"""Independent natural-seed estimates and action counts."""
from collections import Counter
from hashlib import sha256
import gzip
import os
import orjson
from orl_job import JOB, HERE, read, open_pin, pin
from fit_contrasts import families
from rl_metrics import summarize


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    raw = orjson.dumps(data,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    temp = path.with_name(f"{path.name}.{os.getpid()}.writing")
    temp.write_bytes(gzip.compress(raw,compresslevel=2,mtime=0) if path.suffix==".gz" else raw)
    temp.replace(path)


def aggregate(panel):
    src = JOB/"panels"/panel/"result.json"
    path = JOB/"analysis"/(panel+".json")
    if path.exists():
        cache = read(path)
        assert cache["panel"]==pin(src)
        return orjson.loads(gzip.decompress(open_pin(cache["rows"]).read_bytes())),cache["stats"]
    rows = []
    action_count = Counter()
    changes = Counter()
    digest = sha256()
    for item,key in families(panel):
        assert len(item["worlds"])==1
        digest.update(bytes.fromhex(key))
        row = item["worlds"][0]
        for d in row["decisions"]:
            if d["reason"]=="policy":
                label = f'{d["act"]}/{d["kind"]}'
                action_count[label] += 1
                changes[label] += d["choice"]!=d["base"]
        row["overrides"] = sum(d["choice"]!=d["base"] for d in row["decisions"])
        for k in ("verified","metrics_search","witness","decisions","tape"):
            row.pop(k,None)
        rows.append(row)
    stats = summarize(rows)
    stats.update(eligible=action_count,changed=changes,changed_worlds=sum(r["overrides"]>0 for r in rows),
        experience_sha256=digest.hexdigest(),model=read(src.parent/"plan.json")["spec"]["model"])
    cache = path.with_suffix(".gz")
    write(cache,rows)
    write(path,dict(stats=stats,rows=pin(cache),panel=pin(src)))
    print(panel,stats["wins"],stats["resolved"],stats["changed_worlds"],flush=True)
    return rows,stats


def order(stats):
    return tuple(round(stats["means"][k]*stats["resolved"]) for k in ("clear2","reach2","clear1"))
