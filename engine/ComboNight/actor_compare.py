"""All actor heads on the identical generation-one development decisions and masks."""
from train_actor import *
paths=sorted((DATA/"g1-actor/dev").glob("*.gz"))
tables={"c":Table(12),"e":Table(8)};dev=Samples(paths,tables)
cache=[torch.tensor(tables[k].rows,device=device,dtype=torch.float32) for k in ("c","e")]
results={}
for name in ("actor0-best","actor-prefix-best","actor1-best"):
    m=Actor().to(device).eval();m.load_state_dict(torch.load(MODEL/(name+".pt"),map_location=device,weights_only=False)["model"])
    results[name]=evaluate(m,dev,cache)
write(OUT/"actor-common-development.json",dict(worlds=len(dev.worlds),counts=dev.counts,models=results))
