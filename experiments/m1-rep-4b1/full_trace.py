"""Persist complete sample-783 layer vectors on Rust and on the original 768-row CUDA batch."""
from diagnose import *
from common import gz,save

@torch.no_grad()
def trace():
    configure()
    rows=pickle.loads((OUT/"selected.pkl").read_bytes())
    db=read(WORK/"dataset.json")
    cp=load(RUN/"latest.pt")
    idx=783
    pred,native_layers=native([rows[idx][1]],OUT/"reconstruction","singleton-trace",0)
    net=network("B2",db,"cuda")
    net.load_state_dict(cp["model"])
    net.eval()
    corpus=Rollout([r[1] for r in rows],"B2","cuda",True,False)
    d=corpus.select(torch.arange(768,1536))
    pos=idx-768
    entity=d["owner"]==pos
    act=d["action_owner"]==pos
    raw={"rust":native_layers}
    for label in ("old","final"):
        result={}
        def collect(fr,event,arg):
            if event=="return" and fr.f_code is Policy.forward.__code__:
                v=fr.f_locals
                n=len(entity)
                result.update(identity=v["ident"][entity],raw=v["raw"][entity],independent=v["independent"][entity],
                    hidden=v["x"][entity],context=v["context"][pos],actor_ctx=v["context_a"][pos],
                    value_ctx=v["context_v"][pos],mix=v["mix"][act],actor=v["ah"][act],
                    bags=torch.cat((v["sparse"][:n][entity],v["sparse"][n:][act])),
                    critic_input=torch.cat((v["context_v"][pos],v["menu"][pos],v["public"][pos])))
                if label=="final":result["actor_first"]=v["z"][pos]
                # Direct actor fuses four terms. Re-evaluate each constituent with the same rows for attribution.
                result.update(action=net.action(v["sparse"][n:])[act],source=net.source(v["role"][v["si"]])[act],
                    target=net.target(v["role"][v["ti"]])[act],global_action=net.global_action(v["context_a"])[pos])
        hooks=[]
        def record(layer,key,gather,inp=False):
            def capture(_,args,out):
                result[key]=gather(args[0] if inp else out)
            hooks.append(layer.register_forward_hook(capture))
        for layer,key in ((net.cat,"category"),(net.numerical,"numerical"),(net.mechanism,"mechanism")):
            record(layer,key,lambda o:o[entity])
        record(net.residual,"residual_input",lambda o:o[entity],True)
        record(net.actor_ctx[0],"actor_first",lambda o:o[pos])
        record(net.value_ctx[0],"value_first",lambda o:o[pos])
        record(net.critic,"critic",lambda o:o[pos].tanh())
        sys.setprofile(collect)
        try:li,lp,v,_=net(d,direct_actor=True,ordered_pool=label=="final")
        finally:
            sys.setprofile(None)
            for h in hooks:h.remove()
        raw[label]={k:t.flatten().double().cpu().tolist() for k,t in result.items()}
        assert set(raw[label])==set(native_layers)
        raw[label].update(logits=li[act].tolist(),lp=lp[act].tolist(),prob=lp[act].exp().tolist(),values=v[pos].tolist())
    native_layers.update(**pred[0],lp=np.log(pred[0]["prob"]).tolist())
    gz(HERE/"sample-783-layers.json.gz",raw)
    save(HERE/"sample-783-errors.json",{label:{k:float(np.max(np.abs(np.array(a)-native_layers[k]))) for k,a in raw[label].items()} for label in ("old","final")})

if __name__=="__main__":trace()
