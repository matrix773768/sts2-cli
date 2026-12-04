"""Frozen outside, value, and native audit interfaces. This study writes exclusively to REP-12C."""
from paths import *
sys.path.insert(0,str(HERE.parent/"ComboNight"))
import wire, worlds, tape_audit, exact_score
from wire import native,full,orjson,torch,Score,assets,dump,load
from functools import lru_cache
from collections import Counter
from math import comb
torch.set_num_threads(1)
native.LOG=wire.LOG=LOG
# The tape replayer is read-only and verifies all actually executed actions.
SPLITS={"gate":(4290000000,16),"dev":(4290100000,64),"battle":(4290200000,128),"run":(4290300000,4096)}
worlds.DATA=LOG/"roots"
worlds.SPLITS=SPLITS
os.environ["REP12B_QUIET"]="1"
BASE_EXE=BASE/"target/release/rep12a1_default.exe"
AUDIT=wire.binary("audit-v1")
PIN=read(REPO/"experiments/m1-rep-12b-night/protocol.json")["frozen"]
def value():
    sc=Score()
    sc.model.load_state_dict(torch.load(assets.verify(PIN["old_value"]),map_location="cpu",weights_only=False)["model"])
    return exact_score.ExactScore(sc)
def sim(jobs,exe,outer=None,pick=None):
    return native.simulate(jobs,outer,exe=exe,extra=pick)
def roots(split,n):
    return worlds.roots(split,n)
def prepare(split,n):
    worlds.baseline(split,n)
    rows=roots(split,n)
    print(split,n,len(rows),flush=True)
    return rows

@lru_cache(maxsize=4096)
def absent(n,take,avoid):
    assert 0<=avoid<=n and 0<=take<=n
    return comb(n-avoid,take)/comb(n,take) if n-avoid>=take else 0.0

def best_expectation(packet,base,pass_value,group_values):
    # Integrate the survival function of the maximum across two independent
    # without-replacement pools (middle, then reshuffled discard) and known cards.
    high=sorted(zip(group_values,packet["groups"]),key=lambda x:-x[0])
    a,b=packet["bag"];c,d=packet["shuffle"];missing=1.;ka=kb=0;result=0.
    for val,g in high:
        if val<=pass_value:break
        ka+=g["middle"];kb+=g["discard"]
        after=0. if g["known"] else absent(a,b,ka)*absent(c,d,kb)
        result+=(missing-after)*val;missing=after
        if missing==0.:break
    return result+missing*pass_value

class Judge:
    def __init__(self,sc,alpha,detail=False):
        self.sc=sc;self.alpha=alpha;self.detail=detail;self.rows=[]
    def __call__(self,q):
        begin=time.perf_counter_ns();opts=q["c_menu"];ends=[o["end"] for o in opts]
        cost=Counter(menus=1,candidates=len(opts))
        old=self.sc.values(ends,q["deck"])
        cost.update(base_forward=int(any(not b.get("terminal") for b in ends)),base_rows=sum(not b.get("terminal") for b in ends))
        unique=[];seen={};refs=[];packets=[];diag=[]
        def insert(b,delta):
            if delta is None:return None
            if delta.get("terminal") is True:return ("value",float(delta["hp"]))
            board=b|delta
            key=orjson.dumps(board)
            if key not in seen:seen[key]=len(unique);unique.append(board)
            else:cost["successor_cache_hits"]+=1
            return ("index",seen[key])
        sidecars=q.get("approx_packets") or [None]*len(opts)
        assert len(sidecars)==len(opts)
        for end,p in zip(ends,sidecars):
            packets.append(p)
            if end.get("terminal"):cost["real_terminal"]+=1;refs.append(None);continue
            cost["live"]+=1
            if p is None or "missing" in p:
                if p:cost["transitions"]+=p["transitions"]
                cost["unavailable_"+(p.get("missing","missing") if p else "off")]+=1;refs.append(None);continue
            assert p["approx"];cost.update(probed=1,attempts=p["attempts"],failed=p["failed"],transitions=p["transitions"],types=p["types"],considered=len(p["groups"]),known_top=bool(p["top"]),retained=bool(p["retained"]),reshuffle=bool(p["shuffle"][1]))
            cost["shared_attack_hits"]+=p.get("shared_attack_hits",0)
            pass_ref=insert(end,p["pass"][1]);cost["method_"+p["pass"][0]]+=1
            group_refs=[]
            for g in p["groups"]:
                gs=[]
                for target,method,delta in g["outcomes"]:
                    cost["method_"+method]+=1;gs.append(insert(end,delta))
                    if delta is not None:
                        next_hp=delta.get("hp",end["hp"])
                        cost.update(shift_pairs=1,shift_hp=next_hp-end["hp"],estimated_dead=int(next_hp==0),source_hp=end["hp"])
                group_refs.append(gs)
            refs.append((pass_ref,group_refs))
        forward=time.perf_counter_ns()
        scores=self.sc.values(unique,q["deck"]) if unique else []
        cost["probe_forward"]+=int(bool(unique));cost["probe_rows"]+=len(unique)
        cost["probe_forward_ns"]+=time.perf_counter_ns()-forward
        def resolve(ref,base):
            if ref is None:return base
            return ref[1] if ref[0]=="value" else scores[ref[1]]
        probclock=time.perf_counter_ns();oldcache=absent.cache_info()
        probe=[]
        for i,(p,ref) in enumerate(zip(packets,refs)):
            if ref is None:probe.append(old[i]);diag.append(None);continue
            default=resolve(ref[0],old[i]);vals=[]
            for g,group in zip(p["groups"],ref[1]):
                # A failed legal branch gets the raw C estimate as its explicit proxy.
                # An unplayable type confers only the pass opportunity.
                v=[resolve(x,old[i]) for x in group]
                if len(group)<g["legal"]:v.append(old[i])
                vals.append(max([default,*v]))
            probe.append(best_expectation(p,old[i],default,vals))
            diag.append(dict(pass_value=default,values=vals) if self.detail else None)
        cost["probability_ns"]+=time.perf_counter_ns()-probclock
        cost["probability_hits"]+=absent.cache_info().hits-oldcache.hits
        cost["probability_misses"]+=absent.cache_info().misses-oldcache.misses
        fixed=[(1-self.alpha)*x+self.alpha*y if not e.get("terminal") else x for x,y,e in zip(old,probe,ends)]
        live=[j for j,e in enumerate(ends) if not e.get("terminal") or e["hp"]>0] or list(range(len(ends)))
        baseline=max(live,key=old.__getitem__);chosen=max(live,key=fixed.__getitem__)
        cost["score_ns"]+=time.perf_counter_ns()-begin
        rec=dict(raw=old,probe=probe,chosen=chosen,baseline=baseline,cost=dict(cost))
        if any(p is not None for p in packets):
            # [card-target attempts, native transitions, failed targets, accepted types,
            #  all available types, shared attack computations, setup failure if any].
            rec["per_candidate"]=[None if p is None else
                [p.get("attempts",0),p["transitions"],p.get("failed",0),len(p.get("groups",[])),p.get("types"),p.get("shared_attack_hits",0),p.get("missing")] for p in packets]
        if self.detail:rec["details"]=diag
        self.rows.append(rec)
        return chosen
if __name__=="__main__":
    if sys.argv[1]=="roots":prepare(sys.argv[2],int(sys.argv[3]))

