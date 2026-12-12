"""Reprice the native ledger and compare each MC boundary to rational replay."""
from math import isclose
from rl_ledger import ledger, inventory


def parts(F,B,U,N,D):
    return [F+B, .02*min(U,5), .02*min(N,6), -.1*min(D,1.5), .15*U, .12*N, -3*D]


def price(x):
    p,u,n,d,U,N,D=x
    return [p,p+u+n+d,p+u+n+D,p+U+N+D]


def minus(x,y):
    return [a-b for a,b in zip(x,y,strict=True)]


def matches(x,y):
    assert all(isclose(a,b,abs_tol=2.e-8) for a,b in zip(x,y,strict=True)),(x,y)


def settle(w,ds,engine,seed):
    from rl_natural import p,actual_tape
    from reward_witness import calculate
    source,=engine.outer_proof.check([p.full(seed,ov_transcript=w["tape"])])
    transcript=source["ov_transcript"]
    assert transcript["end"]==w["ov_end"] and transcript["steps"]==w["steps"]
    audit=actual_tape(engine,seed,w)
    book=ledger(w,ds)
    assert book==ledger(w,ds,transcript,audit)
    balance=calculate(transcript,audit,w)
    end=w["steps"]
    total=parts(**{k:book[k] for k in "FBUND"})
    scored=price(total)
    matches(scored[:2],book["R"])
    u0,n0=inventory(w["rows"][0]["ov_pre"])
    states={r["step"]:r["ov_pre"] for r in w["rows"]}
    states[end]=w["ov_end"]
    events=[(f["actions"][-1][0]+1,max(0,(f["entry"]-(f["hp"] if f["win"] else 0))/f["before"][0]-.15))
            for f in w["settled"] if f["room"] in ("Normal","Weak","Ordinary")]
    def current(t):
        u,n=inventory(states[t])
        progress=sum(r[1] for r in book["changes"] if r[0]<=t)
        x=parts(progress,0,max(0,u-u0),max(0,n-n0),sum(v for k,v in events if k<=t))
        old,r=balance(t)
        matches(x,parts(**r))
        matches(price(x),[*map(float,old),float(old[1])+.1*min(1.5,r["D"])-3*r["D"],
                        float(old[0])+.03*(5*r["U"]+4*r["N"]-100*r["D"])])
        return x
    after=current(end)
    matches(after,total)
    for transition in reversed(book["transitions"]):
        before=current(transition["step"])
        immediate=minus(price(after),price(before))
        future=minus(scored,price(before))
        matches(immediate[:2],transition["reward"])
        matches(future[:2],transition["G"])
        transition.update(G=future,reward=immediate,parts=minus(total,before))
        after=before
    matches(price(after)[:2],book["prefix"])
    book.update(R=scored,prefix=price(after),replayed=True)
    # The older two-column changes ledger is only used during verification.
    del book["changes"]
    return book
