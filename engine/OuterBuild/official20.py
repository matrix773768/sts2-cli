"""Official two-act P2 runner and the versioned B2-NBC battle kernel."""
from argparse import ArgumentParser
import sys
from time import perf_counter

from paths20 import BASE, OUT, POLICY, REPO, ROUTE, RAW, open_pin, read, save, sha, sources
from chance_archive import references
from native22 import RouteSession, digest
from act22 import parity

sys.path.insert(0, str(REPO / "engine"))
from OuterRoute import Official

ARM = "B2-NBC"
ROUTES = {"ordinary": {"value": "J-B-2048", "search": 96, "chance": ["B", "C"]},
          "elite": {"value": "B40@98304", "search": 96, "chance": ["B"]},
          "boss": {"value": "B40@98304", "search": 96, "chance": ["B"]},
          "unknown": {"value": "J-B-2048", "search": 96, "chance": []}}
CHANCE = {"policy": "P-A", "samples": 2, "margin_hp": 1, "strictly_greater": True,
          "max_C_first_actions": 4}
DOCS = ("m1-rep-18-chance-2.2-results", "m1-rep-19-bootstrap-0-results", "m1-rep-16-ceiling-2-results",
        "m1-rep-11a-architecture", "m1-rep-11c-results", "m1-rep-11d-results", "m1-rep-5-results")


def freeze():
    old = read(ROUTE / "provenance.json")["route"]
    build = read(ROUTE / "build.json")
    direct = read(ROUTE / "direct-results.json")
    assert direct["assigned"] == 1024
    comparison = direct["comparisons"]["B2-NBC-J0"]
    assert comparison["clear"]["ci"][0] > 0
    spec = dict(schema="sts2.rep.battle-policy.v1", id=ARM, version="0.113.0",
                player="Ironclad", ascension=10, save_load=False, actor="U5313",
                engine=build["binary"], jb=old["jb"], b40=old["hard"], outside=old["outside"],
                routes=ROUTES, conditional=CHANCE,
                ending_guard=None, outside_identity={"card_reward":"B-XL@32000", "other":"REP-5"},
                promotion={"base":BASE, "source":"experiments/m1-rep-18-chance-2.2/direct-results.json",
                           "source_sha256":sha(ROUTE/"direct-results.json"), "user_cost_override":True},
                historical={"B2-NB":"low-cost candidate", "B2":"historical research route",
                            "J0":"J-B-2048 + U5313 + O96 in every room"},
                entry="python engine/OuterBuild/official20.py SEED")
    for asset in references(spec):
        open_pin(asset)
    save(POLICY,spec)
    save(OUT/"provenance.json",dict(base=BASE, domains=sources(),
         documents={d:sha(REPO/"docs"/(d+".md")) for d in DOCS}, policy_sha256=sha(POLICY)))


class BattleKernel(RouteSession):
    """Frozen Act I session used by the original battle proof and its subclasses."""
    def __init__(self):
        self.identity=read(POLICY)
        lineage=read(ROUTE/"provenance.json")["route"]
        assert self.identity["id"]==ARM and self.identity["ending_guard"] is None
        assert self.identity["routes"]==ROUTES and self.identity["conditional"]==CHANCE
        assert sha(POLICY)==read(OUT/"provenance.json")["policy_sha256"]
        assert self.identity["engine"]==read(ROUTE/"build.json")["binary"]
        assert all(self.identity[key]==lineage[name] for key,name in (("jb","jb"),("b40","hard"),("outside","outside")))
        for asset in references(self.identity):
            open_pin(asset)
        super().__init__(raw=RAW,cached_proof=True)

    def actual(self,seed,trace=False):
        return self.world(seed,ARM,trace=trace)


def confirm():
    begin=perf_counter()
    session=BattleKernel()
    rows=[]
    try:
        for record in read(ROUTE/"engineering.json")["rows"]:
            seed=record["seed"]
            old=read(open_pin(record["file"]))["arms"][ARM]
            world,new=session.actual(seed,trace=True)
            assert new["verified"],new.get("failure")
            parity(old,new)
            def prices(row):
                return [{**q,"samples":[{k:v for k,v in s.items() if k!="native_profile"} for s in q["samples"]]}
                        for q in row["c_receipts"]]
            assert prices(old)==prices(new),seed
            for a,b in zip(old["recorded_queries"],new["recorded_queries"],strict=True):
                fields={key for key in a.keys()|b.keys() if a.get(key)!=b.get(key)}
                if fields-{"generation_ns","native_profile","plan_ns"}:
                    raise AssertionError((seed,a.get("step"),fields,
                                          {k:(a.get(k),b.get(k)) for k in fields if k in {"stats","scope"}}))
            rows.append(dict(seed=seed, tape=digest(world["tape"]), b=len(new["b_receipts"]), c=len(new["c_receipts"]),
                             conditional_B=new["b_label_verified"],conditional_C=new["c_label_verified"]))
    finally:
        session.close()
    save(OUT/"promotion-replay.json",dict(passed=True, policy=sha(POLICY), rows=rows, wall_s=perf_counter()-begin))
    print("official replay passed",len(rows),flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("action",help="A10 NoSL world seed, or historical kernel command freeze/confirm")
    cli.add_argument("--legacy",action="store_true",help="run the original Act I battle kernel")
    args=cli.parse_args()
    if args.action in {"freeze","confirm"}:
        {"freeze":freeze,"confirm":confirm}[args.action]()
    else:
        route=BattleKernel() if args.legacy else Official()
        try:
            _,result=route.actual(int(args.action))
            print({k:result.get(k) for k in ("arm","outer","combat","seed","status","verified","verification",
                                             "clear1","clear2","signature","wall_s","failure")})
            if not result["verified"]:
                raise SystemExit(1)
        finally:
            route.close()
