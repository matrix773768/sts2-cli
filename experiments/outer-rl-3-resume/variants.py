"""Factorial interventions: fix one failure mode at a time and separate credit targets."""
from resume_job import *


def m3(alpha=0.,**params):
    return dict(source="m3",alpha=alpha,**params)


def path(fit="prior",target="horizon",margin=.015,sigma=.0,acts=(1,2)):
    return dict(source="pair",model=pin(JOB/f"learn/{fit}.json"),objective=target,
                margin=margin,sigma=sigma,acts=list(acts))


def camp(a=.76,b=.75):
    return dict(source="camp",threshold=[a,b])


def rules(**mapping):
    policy=dict(method="credit",rules=mapping)
    if any(rule["source"]=="m3" for rule in mapping.values()):
        policy["checkpoint"]=read(JOB/"models/M3.json")["checkpoint"]
    return policy


def variants(fit):
    free={k:m3(tie_safe=True) for k in ["card","route","rest","smith"]}
    pred=path(fit)
    h=path(fit,margin=.015,sigma=.35)
    late=path(fit,margin=.02,acts=(2,))
    return dict(
        tie=rules(**free),
        fill=rules(card=m3(skip_only=True)),
        reorder=rules(card=m3(keep_skip=True)),
        road=rules(route=m3()),
        mix=rules(route=m3(.03),rest=camp()),
        direct=rules(route=path(fit,"win"),rest=path(fit,"win")),
        horizon=rules(route=pred,rest=pred),
        route=rules(route=pred),
        camp=rules(rest=camp()),
        late=rules(route=late,rest=camp()),
        robust=rules(route=h,rest=camp()),
        adaptive=rules(route=h,rest=path(fit,margin=.008,sigma=.25)),
        cards=rules(card=path(fit,margin=.05,sigma=.8)),
        safety=rules(route=path(fit,"survival",margin=.02),rest=camp(.7,.8)),
        value=rules(route=path(fit,"survival",margin=.02),rest=path(fit,"survival",margin=.01)),
        priorless=rules(route=path(fit,"horizon",margin=0.),rest=path(fit,"horizon",margin=0.)),
        separate=rules(route=m3(.1),card=m3(.1,keep_skip=True),rest=camp()),
        hybrid=rules(route=h,rest=camp(),card=m3(.03,keep_skip=True)),
    )


def register(name,policy):
    fixed(JOB/f"models/{name}.json",policy)
    return name


def panel(name,first,count,policy,**kwargs):
    active()
    verify_backend()
    model=register(name,policy) if policy is not None else None
    return stock.supervise(name,first,count,"eval" if model else "legacy",model,**kwargs)
