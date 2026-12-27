"""Reopen each public parent for the resource head. Bind every menu to its source."""

from menus import *


def make(loc):
    rec = read(loc / "menus.json")
    feats = np.load(loc / "features.npz")["X"]
    parents = []
    current = None
    for m in rec["menus"]:
        if current != m["src"]:
            current = m["src"]
            path, h = rec["sources"][current]
            buf = (LOG / path).read_bytes()
            assert sha(buf) == h
            rows = orjson.loads(gzip.decompress(buf))["rows"]
        r = rows[m["row"]]
        assert r["seed"] == m["seed"]
        root = r["group"]["public"]["board"]
        parents.append([*feats[m["start"], :40], *rule(root)])
    with (loc / "parents.npy").open("xb") as f:
        np.save(f, np.array(parents, "f4"))


if __name__ == "__main__":
    guard()
    make(OUT / sys.argv[1])
