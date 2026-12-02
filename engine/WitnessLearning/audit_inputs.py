"""Independent numeric/mask fixtures and native deployment parity for validation Best."""
from settings import *


def collect_logits():
    from native_jobs import Dataset, workers, run, script
    ds = Dataset()
    part = "validation"
    selected = gz(CACHE / "validation-routes.json.gz")
    labels = gz(CACHE / "validation-labels.json.gz")
    best = js(MODELS / "best.json")["files"]["weights"]
    rows = []
    with workers(assets.verify(best).parent) as w:
        for off in range(0, 40, 8):
            chunk = labels[off:off+8]
            jobs = []
            for label in chunk:
                route = selected[label["route"]]
                item = ds.source(part, route["episode"])
                ep = item["episode"]
                jobs.append(dict(item["job"], prefix=item["root"]["prefix"],
                            script=script(ep, len(ep["steps"])), sample=True, eval=False,
                            audit_menu=True, witness=False))
            for label, row in zip(chunk, run(w, jobs), strict=True):
                route = selected[label["route"]]
                assert row["valid"] and row["script_hits"] == row["steps"]
                for state, menu in zip(label["steps"], row["menus"][route["begin"]:route["end"]], strict=True):
                    assert state["physical"] == [p[2] for p in menu[3]]
                    rows.append(menu[0])
    ds.close()
    zipout(RUN / "best-native-scores.json.gz", rows)


def check():
    from model_io import initial, torch, np, prior, Rollout
    from contract import FIELDS
    def batch_input(records):
        return Rollout(records, "B2", "cuda", True, False).select(torch.arange(len(records)))
    db, h = initial()
    mask = np.array([r[1] for r in db["rows"]])
    source = js(REPO / "experiments/m1-rep-7a1/numeric.json")["R3"]
    frames = js(assets.verify(source["episodes"]))[0]["detail"]
    packed = assets.verify(source["packed"])
    cases = {}
    audit = {}
    with torch.no_grad():
        for tag, path in (("A", None), ("B", js(MODELS / "best.json")["files"]["model"])):
            if path:
                h.net.load_state_dict(torch.load(assets.verify(path), map_location="cpu", weights_only=False)["model"])
            h.net.eval()
            reader = prior.Reader(packed)
            rows = known = applicable = slots = 0
            numeric_error = direct_error = 0.
            for i in range(14):
                record = reader.frame(mask)[1]
                frame = frames[i]
                d = Rollout([record], "B2", "cuda", True, False).select(torch.tensor([0]))
                scores, probs, *_ = h.forward(d, torch.tensor([2], device="cuda"), 1.5)
                n = np.asarray(frame["native_numeric"], dtype=np.float32)
                err = abs(n - d["num"].cpu().numpy()).max()
                numeric_error = max(numeric_error, float(err))
                rows += len(n)
                known += int(n[:,1::3].sum())
                applicable += int(n[:,2::3].sum())
                observed = h.numbers.cpu().numpy()
                np.testing.assert_equal(record.act, frame["physical"])
                kinds = record.ids[np.r_[0, record.ends[:record.n-1]]]
                for slot, (src,tgt,_) in enumerate(record.act):
                    vals = []
                    for node, kind, fields in zip((src,tgt,0), (7002,7006,7001), FIELDS):
                        vals.extend(n[node].reshape(24,3)[list(fields)].ravel()
                                    if node >= 0 and kinds[node] == kind else [0]*24)
                    direct_error = max(direct_error, float(abs(vals-observed[slot]).max()))
                    slots += 1
                if i in (5,12,13):
                    ix = source["states"]["BodySlam-" + str(i)]["ix"]
                    logits = scores.cpu().numpy()
                    cases.setdefault(str(i), {})[tag] = dict(
                        action=frame["menu"][ix], block=frame["board"]["block"],
                        observed_damage={5:25,12:0,13:6}[i], rank=1+int((logits>logits[ix]).sum()),
                        logit=float(logits[ix]), probability=float(probs[ix].exp()),
                        predicted_damage=float(h.pred[ix,0]*32), potential_damage=float(h.pred[ix,7]*32))
            assert numeric_error < 1e-6 and direct_error < 1e-6
            audit[tag] = dict(states=14, entities=rows, slots=slots, known=known, applicable=applicable,
                              total_numeric_slots=rows*24, max_numeric_error=numeric_error, max_direct_error=direct_error)
        native = gz(RUN/"best-native-scores.json.gz")
        reader = prior.Reader(assets.verify(js(RUN/"validation-cache.json")["packed"]))
        max_err = 0.
        top_disagreements = 0
        for off in range(0,len(native),48):
            targets = native[off:off+48]
            records = [reader.frame(mask)[1] for _ in targets]
            logits = h.forward(batch_input(records), torch.full((len(records),),2,device="cuda"),1.5)[0].cpu().numpy()
            for z, target in zip(np.split(logits,np.cumsum([r.m for r in records])[:-1]),targets,strict=True):
                max_err=max(max_err,float(abs(z-target).max()))
                top_disagreements += int(z.argmax()!=np.argmax(target))
        assert max_err<1e-4 and top_disagreements==0, (max_err,top_disagreements)
    save(RUN/"numeric-audit.json",dict(historical=audit,body_slam=cases,best_deployment=dict(
             validation_routes=40,states=len(native),candidates=sum(map(len,native)),
             max_native_cuda_logit_error=max_err,top1_disagreements=top_disagreements)))


if __name__ == "__main__":
    if sys.argv[1] == "collect":
        collect_logits()
    else:
        check()
