"""Small exact finite-branch reference for the synthetic additive subset, Python >=3.10.
The caller supplies a trained or test double response function. This is not a game engine.
"""
from dataclasses import dataclass, replace
from math import isfinite, fsum

@dataclass(frozen=True)
class Entity:
    slot: int
    kind: str
    syntax: tuple
    owner: int = 0
    active: bool = True

@dataclass(frozen=True)
class State:
    block: int = 0
    hp: int = 40
    shield: int = 0

@dataclass(frozen=True)
class Event:
    tag: str
    amount: int = 1
    owner: int = 0
    source: int = -1

@dataclass(frozen=True)
class Branch:
    p: float
    state: State
    pending: tuple
    trace: tuple = ()

class Limit(Exception):
    pass

def check(x):
    if type(x) is not int or x < 0:
        raise ValueError('expected nonnegative integer')

def dist(rows):
    # Each option is a JOINT ordered packet, not a list of independent marginals.
    rows = tuple((float(p), tuple(packet)) for p,packet in rows)
    if not rows or any(not isfinite(p) or p<0 for p,_ in rows) or abs(fsum(p for p,_ in rows)-1)>1e-9:
        raise ValueError('probability mass')
    for _,packet in rows:
        for e in packet:
            if not isinstance(e,Event) or not e.tag:
                raise ValueError('event')
            check(e.amount)
    return [(p,packet) for p,packet in rows if p>0]

def rollout(state, entities, actions, respond, max_events=64, max_paths=4096):
    """Synthetic FIFO. Queue replies after pending events. Zero HP terminates.
    Separate calls to respond assume conditional independence given the public snapshot.
    Return complete paths or raise Limit, never silently renormalize a partial tree.
    """
    for value in (state.hp,state.shield,state.block):
        check(value)
    actors=tuple(entities)  # order is given by the public schedule
    if len({a.slot for a in actors}) != len(actors):
        raise ValueError('duplicate slot')
    todo=[Branch(p,state,packet) for p,packet in dist(actions)]
    end=[]
    if len(todo)>max_paths:
        raise Limit('paths')
    while todo:
        b=todo.pop()
        if not b.pending or b.state.hp==0:
            end.append(b)
            continue
        if len(b.trace)>=max_events:
            raise Limit('events')
        e,*tail=b.pending
        s=b.state
        if e.tag=='guard':
            s=replace(s,block=s.block+e.amount)
        elif e.tag=='hit':
            s=replace(s,shield=max(0,s.shield-e.amount),hp=max(0,s.hp-max(0,e.amount-s.shield)))
        parts=[(b.p,tuple(tail),())]
        # All entities see the same delivered event, not a preselected correct listener.
        for a in actors if s.hp else ():
            choices=dist(respond(a,e,s))
            if len(parts)*len(choices)+len(todo)+len(end)>max_paths:
                raise Limit('paths')
            parts=[(p*q,queue+tuple(replace(t,source=a.slot) for t in packet),
                    heard+((a.slot,) if packet else ()))
                   for p,queue,heard in parts for q,packet in choices]
        todo.extend(Branch(p,s,queue,b.trace+((e,heard),)) for p,queue,heard in parts)
    if abs(fsum(b.p for b in end)-1)>1e-8:
        raise ValueError('lost mass')
    return end

def reach(paths, target):
    return fsum(b.p for b in paths if b.state.block>=target)
