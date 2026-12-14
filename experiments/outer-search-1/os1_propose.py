"""Second generation: learn from paired differences of fully executed policies."""
from os1_env import *
from os1_fit import table


def router(target="win",ridge=400,threshold=.01):
    path=JOB/"bank"/f"v1-{target}-{ridge}.json"
    return dict(read(path),threshold=threshold,origin=pin(path))


def improved(ridge=900,cost=.003,mix=.35,keep=True,mixed=False):
    source=JOB/"fits/feedback.json"
    d=read(source)
    fit=next(x["fitted"] for x in d["results"] if x["penalty"]==ridge)
    coef={k:float(v[0]+(.15*v[1]+.08*v[2] if mixed else 0)) for k,v in fit.items()}
    limit=router()["library"] if keep else None
    return dict(method="adapter",adapter="feedback",start=0,dependencies=["os1_feedback.py"],
        values=table("complete")["table"],coef=coef,source=pin(source),cost=cost,mix=mix,
        recommended_only=limit,ridge=ridge,mixed=mixed)


def next_policies(tag):
    if tag=="learn":
        return [("router",router()),("cautious",router("win",400,.035)),("mixed",router("mixed",80,.01)),
                ("feedback",improved()),("moves",improved(200,.004,0.)),
                ("broad",improved(900,.003,.6,False)),("hold",improved(900,.006,.6,True,True))]
    raise KeyError(tag)
