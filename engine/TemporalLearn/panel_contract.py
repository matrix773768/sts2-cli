"""Frozen selection panel keys and eligible-stage criteria."""
from study_paths import HARD, LEARN, OUT, ROOMS, read, seal, sha


def key(entry):
    j=entry["job"]
    return int(j["seed"]),len(j["prefix"])


def panels():
    hp=HARD/"panel.json"; np=HARD/"natural-panel.json"
    h=read(hp)["panels"]; n=read(np)["panels"]["Natural"]
    order=read(LEARN/"ordinary-screen-policy.json")
    assert order["panel"]==sha(np)
    idx={key(x):x for x in n}
    ordinary=[idx[tuple(k)] for k in order["entries"]]
    assert len(ordinary)==128 and all(x["job"]["room"] not in ROOMS for x in ordinary)
    hard=[z for pair in zip(*(h[r][:128] for r in ROOMS),strict=True) for z in pair]
    full=[z for pair in zip(*(h[r] for r in ROOMS),strict=True) for z in pair]
    result=dict(screen=dict(Hard=hard,Natural=ordinary), full=dict(Hard=full,Natural=n))
    assert (len(full),len(n))==(1024,481)
    a=dict(panel_hashes=dict(Hard=sha(hp),Natural=sha(np)),ordinary_identity=sha(LEARN/"ordinary-screen-policy.json"),
           screens={name:[list(key(x)) for x in entries] for name,entries in result["screen"].items()},
           selection=dict(ref="J-B-2048-O96",hard_gain_strictly_positive=True,rescued_gte_added=True,
                          ordinary_floor_HP=-.25,ranking="maximum Hard fixed equal room mean, then earlier step"),
           role="existing development only")
    seal(OUT/"panel-freeze.json",a)
    return result

if __name__=="__main__": panels()
