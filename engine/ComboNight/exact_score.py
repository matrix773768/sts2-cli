"""Reuse public features while keeping the model, row order, padding and network batch shape identical."""
from study import *
from collections import OrderedDict
from functools import lru_cache
import threading

class PublicRows(panel.Inventory):
    def __init__(self):
        super().__init__()
        self.cached_entity=lru_cache(maxsize=32768)(super().entity)
        self.cards=[];self.card_ids={};self.boards=OrderedDict()
        self.table_tensor=torch.zeros((1024,16),dtype=torch.float32);self.materialized=0

    def entity(self,group,zone,kind,details,values):
        return self.cached_entity(group,zone,kind,details,tuple(values))

    def card(self,c):
        raw=orjson.dumps(c,option=orjson.OPT_SORT_KEYS);idx=self.card_ids.get(raw)
        if idx is None:
            idx=len(self.cards);self.cards.extend(panel.card_table([c]));self.card_ids[raw]=idx
        return idx

    def encode(self,b,deck,deck_key):
        key=deck_key,orjson.dumps(b)
        if key in self.boards:
            self.boards.move_to_end(key);return self.boards[key]
        v=dict(b)
        for zone in ("hand","play","discard","exhaust","top","bottom"):v[zone]=list(map(self.card,b[zone]))
        v["bag"]=[(self.card(c),n) for c,n in b["bag"]]
        encoded=self.board(v,deck,self.cards)
        self.boards[key]=encoded
        if len(self.boards)>256:self.boards.popitem(last=False)
        return encoded

    def materialize(self):
        n=len(self.table)
        if n>len(self.table_tensor):
            new=torch.empty((max(n,len(self.table_tensor)*2),16),dtype=torch.float32)
            new[:self.materialized]=self.table_tensor[:self.materialized];self.table_tensor=new
        if n>self.materialized:
            self.table_tensor[self.materialized:n]=torch.tensor(self.table[self.materialized:n],dtype=torch.float32)
            self.materialized=n
        return self.table_tensor[:n]

class ExactScore:
    def __init__(self,original):
        self.original=original;self.model=original.model;self.local=threading.local()
    @torch.inference_mode()
    def values(self,boards,deck,*,indexed=None):
        where=[i for i,b in enumerate(boards) if b.get("terminal") is not True]
        values=[float(b["hp"]) for b in boards]
        if not where:return values
        context=getattr(self.local,"rows",None)
        if context is None or len(context.table)>50000:
            context=PublicRows();self.local.rows=context
        if indexed is None:
            deck_key=orjson.dumps(deck);ids=[context.card(c) for c in deck]
            rows=[context.encode(boards[i],ids,deck_key) for i in where]
        else:
            from score_rows import prepare
            cards, native_ends = indexed
            rows = prepare(context, [native_ends[i] for i in where], deck, cards)
        arr=np.zeros((len(rows),max(map(len,rows))),dtype=np.int32)
        for i,row in enumerate(rows):arr[i,:len(row)]=row
        groups=1+max(len(boards[i]["enemies"]) for i in where)
        predictions=self.model(context.materialize(),torch.from_numpy(arr),groups).tolist()
        for i,x in zip(where,predictions):values[i]-=x
        return values

def bench(key,folder,model_name):
    # All alternatives from this deterministic dev prefix, including no-reference scored menus.
    original=Score()
    if model_name!="old":
        original.model.load_state_dict(torch.load(MODEL/(model_name+".pt"),map_location="cpu",weights_only=False)["model"])
    fast=ExactScore(original);queries=options=0;times=[0.,0.]
    for p in sorted((LOG/folder/key).glob("*.gz"))[:16]:
        for r in load(p)["rows"]:
            for m in r["menus"]:
                if "w" not in m:continue
                ends=[r["states"][o["state"]] for o in m["options"]];answers=[None,None]
                for ix in ((0,1) if queries%2 else (1,0)):
                    start=time.thread_time()
                    answers[ix]=(original,fast)[ix].values(ends,r["deck"])
                    times[ix]+=time.thread_time()-start
                assert answers[0]==answers[1],(key,r["world"],m["step"])
                if model_name=="old":assert answers[0]==m["w"]
                queries+=1;options+=len(ends)
    assert queries>150
    return dict(queries=queries,options=options,cpu_seconds=times,ratio=times[1]/times[0],bit_equal=True)

if __name__=="__main__":
    name=sys.argv[1];results={k:bench(k,f,name) for k,f in [("B","costs"),("M","costs"),("K","cache-dev")]}
    dump(OUT/("exact-score-"+name+".json"),dict(arms=results,source_sha=sha(HERE/"exact_score.py")))
