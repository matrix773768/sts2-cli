"""Offline, partition-scoped route, action, comparison and C access. No collector is started."""
import sqlite3
from itertools import groupby
from functools import lru_cache
from config import *
from replay import expanded, resume_job
from library import decision_state, alternatives

class Dataset:
    def __init__(self, directory=OUT):
        self.directory=Path(directory)
        self._taps=None
        self.db=sqlite3.connect(f"file:{(self.directory/'catalog.sqlite').as_posix()}?mode=ro",uri=True)

    def close(self):
        if self._taps is not None:self._taps.close()
        self.db.close()
        self._archive.cache_clear()

    @lru_cache(maxsize=4)
    def _archive(self,cid):
        name=self.db.execute("select name from collection where id=?",(cid,)).fetchone()[0]
        path=self.directory/"collections"/name
        return Archive(path)

    @staticmethod
    def _check(part):
        if part not in ("learning","validation"):raise ValueError("a frozen partition is required")

    def episode_ids(self,part):
        self._check(part)
        # Read complete bodies in physical shard order. Prefer the follow-up copy of
        # repeated controls so that its complete comparison group accompanies the training sample.
        ordered=self.db.execute("select coll,id from episode where part=? order by coll",(part,))
        for cid,rows in groupby(ordered,key=lambda row:row[0]):
            keep={eid for _,eid in rows}
            for eid in self._archive(cid).index["episodes"]:
                if eid in keep:yield eid

    def source(self,part,eid):
        self._check(part)
        row=self.db.execute("select coll from episode where part=? and id=?",(part,eid)).fetchone()
        if not row:raise KeyError((part,eid))
        return self._archive(row[0]).get(eid)

    def actions(self,part,episode_ids):
        for eid in episode_ids:
            item=self.source(part,eid);ep=item["episode"]
            for i,s in enumerate(ep["steps"]):
                state=decision_state(dict(s,board=expanded(s["board"],ep["cards"])))
                slot=s["chosen_slot"]
                yield dict(episode=eid,step=i,root=ep["root"],world=ep["world"],model=ep["model"],
                           source=ep["source"],policy=ep["policy"],state=state,action=s["action"],
                           native=s["native"],binding=s["physical"][slot],chosen_slot=slot,
                           logits=s["logits"],prob=s["prob"],post_action_events=item["events"]["steps"][i],
                           terminal=ep["status"],reward=ep["reward"])

    def action_batches(self,part,size=128,episode_ids=None):
        if size<1:raise ValueError("batch size must be positive")
        pending=[]
        for row in self.actions(part,self.episode_ids(part) if episode_ids is None else episode_ids):
            pending.append(row)
            if len(pending)==size:
                yield pending
                pending=[]
        if pending:yield pending

    def from_state(self,part,state):
        self._check(part)
        return self.db.execute("select hex(sig),n,mask from route where part=? and state=? order by n,sig",
                               (part,state)).fetchall()

    def route(self,part,signature,episode=None):
        self._check(part)
        sig=bytes.fromhex(signature)
        if episode:
            row=self.db.execute("select coll from episode where part=? and id=?",(part,episode)).fetchone()
        else:
            row=self.db.execute("select coll from route where sig=? and part=?",(sig,part)).fetchone()
        if not row:raise KeyError((part,signature,episode))
        arc=self._archive(row[0])
        db=sqlite3.connect(f"file:{(arc.directory/'index.sqlite').as_posix()}?mode=ro",uri=True)
        try:
            rid=db.execute("select id from route where sig=?",(sig.hex(),)).fetchone()
            if not rid:raise KeyError(signature)
            witness=arc.route(db,rid[0],episode)
            witness.update(partition=part,collection=arc.directory.name)
            effect=witness["effect"]
            effect["all_damage_targets_assigned"]=not bool(effect["unassigned_events"])
            return witness
        finally:db.close()

    def peers(self,part,root,hp,state,horizon):
        self._check(part)
        row=self.db.execute("""select e.coll from episode e join collection c on c.id=e.coll
                   where e.root=? and e.part=? order by (c.name like 'follow-%') desc limit 1""",(root,part)).fetchone()
        if not row:raise KeyError((part,root))
        arc=self._archive(row[0])
        db=sqlite3.connect(f"file:{(arc.directory/'index.sqlite').as_posix()}?mode=ro",uri=True)
        try:
            return [dict(signature=db.execute("select sig from route where id=?",(p[0],)).fetchone()[0],
                    pareto=p[1],extrema=p[2],greedy=p[3],better_local=p[4],better_final=p[5])
                    for p in alternatives(db,root,hp,state,horizon)]
        finally:db.close()

    def continuations(self,part,key):
        """Rows with identical root, HP, physical prefix and within-step ordinal form a matched group."""
        self._check(part)
        if self._taps is None:
            path=self.directory/"boundary-occurrences.sqlite"
            self._taps=sqlite3.connect(f"file:{path.as_posix()}?mode=ro",uri=True)
            self._taps.row_factory=sqlite3.Row
        return [dict(row) for row in self._taps.execute("""select root,h,hex(path) as history,within_step,
            episode,ordinal,hex(suffix_path) as complete_path,next_action,win,reward from tap indexed by tap_key
            where part=? and ckey=? order by root,h,path,within_step,episode""",(part,bytes.fromhex(key)))]

    def boundary(self,part,key,episode=None,ordinal=None):
        self._check(part)
        row=self.db.execute("select coll,ep,ordinal from boundary where key=? and part=?",
                            (bytes.fromhex(key),part)).fetchone()
        if not row:raise KeyError((part,key))
        cid,eid,bi=row
        if episode is not None:
            if ordinal is None:raise ValueError("supply the observed boundary ordinal")
            candidates=self.continuations(part,key)
            if not any(c["episode"]==episode and c["ordinal"]==ordinal for c in candidates):raise KeyError((episode,ordinal))
            cid=self.db.execute("select coll from episode where id=? and part=?",(episode,part)).fetchone()[0]
            eid,bi=episode,ordinal
        item=self._archive(cid).get(eid);ep=item["episode"]
        step,c=ep["boundaries"][bi]
        return dict(episode=eid,step=step,ordinal=bi,C=dict(c,board=expanded(c["board"],ep["cards"])),
                    resume_job=resume_job(item["root"],ep,bi),terminal=ep["status"],reward=ep["reward"])
