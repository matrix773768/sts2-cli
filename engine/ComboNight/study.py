from worlds import *
from organizer import Organizer
def make(key,kind,actor="-",value="old",level="medium",tag="combo-v1",explore=False):
    path=OUT/"policies"/(key+".json")
    if kind=="combo":ep=binary(tag)
    elif kind=="open" or kind=="legacy":ep=assets.resolve(read(OUT/"protocol.json")["frozen"]["open_search"]["path"])
    else:ep=TEACH
    val=read(OUT/"protocol.json")["frozen"]["old_value"] if value=="old" else assets.entry(MODEL/(value+".pt"))
    conf=dict(key=key,kind=kind,actor=assets.entry(MODEL/(actor+".pt")) if actor!="-" else None,
              value=val,binary=assets.entry(ep),level=level,explore=explore,base=read(OUT/"protocol.json")["base"])
    if path.exists():assert read(path)==conf,key
    else:write(path,conf)
    return conf
class Policy:
    def __init__(self,key):
        self.conf=c=read(OUT/"policies"/(key+".json"));self.key=key;self.exe=assets.verify(c["binary"]);self.kind=c["kind"]
        self.actor=Organizer(assets.verify(c["actor"]),c["level"],c["explore"]) if c["actor"] else None
        self.value=Score() if self.kind!="greedy" else None
        if self.value is not None:
            st=torch.load(assets.verify(c["value"]),map_location="cpu",weights_only=False);self.value.model.load_state_dict(st["model"])
    def job(self,j):
        return dict(j,search=self.kind!="greedy",open=self.kind in ("open","combo"),combo=self.kind=="combo",salt=129)
    def sim(self,jobs,outer=None,**kwargs):
        return simulate([self.job(j) for j in jobs],self.exe,outer=outer,value=self.value,organize=self.actor,**kwargs)
def pack_menus(w):
    states=[];ids={}
    for m in w["search_log"]:
        for o in m["options"]:
            b=o.pop("end");enc=orjson.dumps(b)
            if enc not in ids:ids[enc]=len(states);states.append(b)
            o["state"]=ids[enc]
    return states,w["search_log"]
def panel_run(stage,split,n,keys):
    batch=roots(split,n);assert len({j["seed"] for j,f in batch})>=n*.95
    for key in keys:
        pol=Policy(key);dest=LOG/stage/key;dest.mkdir(exist_ok=True,parents=True)
        if stage=="final-battle":
            from runtime_gate import apply
            apply(pol,read(OUT/"final-seal.json"))
        if (dest/"clock.json").exists():continue
        cpu=job_cpu();begin=time.time();prior_chunks=len(list(dest.glob("*.json.gz")));tasks=[batch[i:i+4] for i in range(0,len(batch),4)]
        def one(i):
            p=dest/f"{i:05}.json.gz"
            if p.exists():return
            xs=tasks[i];start=time.perf_counter();worlds=pol.sim([j for j,f in xs]);rows=[]
            for (j,base),w in zip(xs,worlds):
                f,=w["settled"];states,menus=pack_menus(w)
                if pol.kind=="greedy":assert f["hp"]==base["hp"] and [a[1] for a in f["actions"]]==[a[1] for a in base["actions"]]
                rows.append(dict(world=j["seed"],entry_step=len(j["prefix"]),floor=j["floor"],enc=j["enc"],room=j["room"],entry=f["entry"],hp=f["hp"],win=f["win"],
                    potions=f["potions"],belt=base["before"][3],deck=base["deck_def"],actions=f["actions"],C_steps=[c[0] for c in f["cs"]],states=states,menus=menus))
            dump(p,dict(rows=rows,seconds=time.perf_counter()-start))
        with concurrent.futures.ThreadPoolExecutor(2 if os.getenv("REP12B_QUIET") else 6) as pool:list(pool.map(one,range(len(tasks))))
        dump(dest/"clock.json",dict(seconds=time.time()-begin,job_cpu_s=job_cpu()-cpu,started=begin,preexisting_chunks=prior_chunks,quiet=bool(os.getenv("REP12B_QUIET")),worlds=n,fights=len(batch),key=key));print(stage,key,len(batch),time.time()-begin,flush=True)
def certify(stage,split,n,keys):
    import replay
    replay.LOG=LOG;replay.OUT=OUT;replay.roots=roots;replay.EXE=assets.resolve(read(OUT/"protocol.json")["frozen"]["open_search"]["path"])
    replay.native.LOG=LOG
    replay.audit(stage,split,n,keys,workers=2 if os.getenv("REP12B_QUIET") else 6)
if __name__=="__main__":
    task=sys.argv[1]
    if task=="base":
        make("A","greedy");make("O","legacy");make("B","open");make("probe","combo","actor0-4096")
    elif task=="actor0":
        for k,l in [("L","low"),("M","medium"),("H","high")]:make(k,"combo","actor0-best",level=l)
    elif task=="make":make(*sys.argv[2:])
    else:(certify if task=="audit" else panel_run)(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5].split(","))
