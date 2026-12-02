"""Observable operation types before a payoff in archived combo-flagged routes."""
from collections import Counter,defaultdict
from demand_config import *
from native_jobs import Dataset
def zones(board,cards):
    def count(k):
        if k=="bag":
            c=Counter()
            for i,n in board[k]:c[cards[i]["kind"]]+=n
            return c
        return Counter(cards[i]["kind"] for i in board[k])
    return count("hand"),count("bag")+count("top")+count("bottom"),count("discard")+count("exhaust"),count("top")
def types(steps,cards,i):
    before=steps[i]["board"];after=steps[i+1]["board"]
    if steps[i]["action"]=="EndTurn":return set()
    h,d,p,t=zones(before,cards);hh,dd,pp,tt=zones(after,cards)
    out=set()
    if (hh-h)&(d-dd):out.add("draw_to_hand")
    if (p-pp)&((hh-h)+(tt-t)):out.add("pile_to_hand_or_top")
    if after["energy"]>before["energy"]:out.add("net_energy")
    if hh-h:out.add("hand_addition")
    if before["powers"]!=after["powers"]:out.add("power_change")
    return out
def main():
    db=readonly(OUT/"census.sqlite");ds=Dataset()
    locations=dict(ds.db.execute("select id,coll from episode"))
    parts=defaultdict(lambda:defaultdict(list))
    for part,full,ep,i,j in db.execute("select part,full,ep,i,j from seen where flags&16"):
        parts[locations[ep]][ep].append((part,full,i,j))
    counts=defaultdict(Counter)
    for cid,need in parts.items():
        arc=ds._archive(cid)
        for name in {arc.index["episodes"][e][0] for e in need}:
            for item in arc.shard(name):
                ep=item["episode"];rr=need.get(ep["id"],[])
                if not rr:continue
                cache={}
                for p,f,i,j in rr:
                    seen=set()
                    for k in range(i,j-1):
                        if k not in cache:cache[k]=types(ep["steps"],ep["cards"],k)
                        seen.update(cache[k])
                    c=counts[p+("-full" if f else "-suffix")]
                    c.update(seen);c["total"]+=1
    save(OUT/"prep-census.json",counts)
if __name__=="__main__":main()
