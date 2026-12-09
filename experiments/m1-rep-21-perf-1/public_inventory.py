"""Model-independent public inventory and weight-versioned capability shards."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from bench import HERE, REPO, ROOT
from op_paths import ASSET, BS, OUT, OV, open_pin, pin, read, save, sha
from op_features import ProgressBV
from ov_features import CONSTRUCTION_KEYS, query_ids, query_lock
import ov_labels

SCHEMA = "sts2.rep.public-inventory.v1"
CAPABILITY = "sts2.rep.capability.v1"
TOLERANCE = dict(rtol=2e-5,atol=2e-4)


def fingerprint(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",", ":"),ensure_ascii=False).encode()).hexdigest()


def load_arrays(ref):
    with np.load(open_pin(ref),allow_pickle=False) as payload:
        return {k:payload[k] for k in payload.files}


def contract():
    files = ("engine/OuterValue/ov_labels.py","engine/OuterValue/ov_features.py",
             "engine/BuildValue/bv_features.py","engine/BuildValue/enemy_features.py")
    return dict(schema=SCHEMA,game="0.113.0",role="Ironclad A10 NoSL",
                query_panel=list(map(list,query_lock())),contract_files={p:sha(REPO/p) for p in files})


def locked_shards(manifest):
    lock=read(OUT/"source-lock.json")["history"]
    for role,ids in (("train",[r["shard"] for r in manifest["relabel"]]),("confirm",[0])):
        source=OV/f"production-{role}.json"
        previous=OV/f"labels-{role}.json"
        assert sha(source)==lock[role]["manifest"] and sha(previous)==lock[role]["legacy_labels"]
        producer={r["spec"]["seed"]:r for r in read(source)["pins"]}
        old=read(previous)
        updated=read(OUT/f"labels-{role}.json")
        for i in ids:
            entry=old["index"][i]
            yield dict(role=role,index=i,worlds=entry["worlds"],rows=entry["rows"],legacy=entry["tensors"],
                       metadata=entry["records"],production=updated["index"][i]["tensors"],
                       sources=[producer[world] for world in entry["worlds"]])


def shard_name(item):
    return f'{item["role"]}-{item["index"]:05d}'


def source_rows(item):
    rows = []
    for source in item["sources"]:
        row = read(open_pin(source["file"]))
        assert row["spec"]==source["spec"] and row["verified"] and row["result"]["arm"]=="B2-NBC"
        rows.append(row)
    return rows


def compare_fixed(arrays, item):
    with np.load(open_pin(item["legacy"]),allow_pickle=False) as archive:
        for key,array in arrays.items():
            if key not in {"state","bv"}:
                assert np.array_equal(array,archive[key]),(shard_name(item),key)


def store_l1(folder,item,rows,public_contract):
    bank,stats=ov_labels.feature_rows(rows,item["role"])
    columns,metadata=bank.fixed_arrays()
    columns["query"] = np.asarray([query_ids(query_lock(),s) for s in bank.states],np.uint8)
    assert len(metadata)==item["rows"] and all(set(s)==set(CONSTRUCTION_KEYS) for s in bank.states)
    assert metadata==read(open_pin(item["metadata"])),shard_name(item)
    compare_fixed(columns,item)
    assert not columns["mask"][np.asarray(["alt" in r for r in metadata],dtype=bool)].any()
    stem = shard_name(item)
    state_path = folder / f"{stem}.states.json.gz"
    metadata_path = folder / f"{stem}.supervision.json.gz"
    columns_path = folder / f"{stem}.static.npz"
    save(state_path,bank.states)
    save(metadata_path,metadata)
    ov_labels.store_arrays(columns_path,columns)
    identity=dict(contract=public_contract,role=item["role"],index=item["index"],worlds=item["worlds"],
                  inputs=[r["file"] for r in item["sources"]],legacy=item["legacy"],metadata=item["metadata"])
    receipt=dict(identity=identity,key=fingerprint(identity),state=pin(state_path),columns=pin(columns_path),
                 training_metadata=pin(metadata_path),stats=stats,rows=item["rows"],states=len(bank.states))
    save(folder / f"{stem}.json",receipt)
    return receipt


def load_l1(folder,item,public_contract):
    receipt=read(folder / f"{shard_name(item)}.json")
    want=dict(contract=public_contract,role=item["role"],index=item["index"],worlds=item["worlds"],
              inputs=[r["file"] for r in item["sources"]],legacy=item["legacy"],metadata=item["metadata"])
    if receipt["identity"]!=want or receipt["key"]!=fingerprint(want):
        raise ValueError(f"Stale public inventory {shard_name(item)}")
    return receipt,load_arrays(receipt["columns"])


def predictor(device,version):
    sealed=read(BS/"model-sealed.json")
    best=sealed["best"]["BV64-PROGRESS"]
    bv=ProgressBV(device)
    if version=="best":
        return bv,best["file"]
    if version=="latest":
        weights=sealed["latest_file"]
    else:
        path=(ASSET / version).resolve()
        if Path(version).is_absolute() or not path.is_relative_to(ASSET.resolve()) or path.suffix!=".pt":
            raise ValueError("Supply a checkpoint path relative to sts2-assets")
        weights=pin(path)
    pack=torch.load(open_pin(weights),map_location="cpu",weights_only=True)
    if version=="latest":
        assert pack["step"]==sealed["latest"] and pack["freeze"]==sealed["freeze"]
    if pack.get("role")=="BV64-PROGRESS":
        parameters=pack["weights"]
    elif "role" not in pack and "BV64-PROGRESS" in pack["weights"]:
        parameters=pack["weights"]["BV64-PROGRESS"]
    else:
        raise ValueError("The checkpoint does not contain BV64-PROGRESS weights")
    bv.model.load_state_dict(parameters,strict=True)
    return bv,weights


def model_contract(weights,device):
    files=("engine/BuildValue/model_bv.py","engine/BuildValueScale/bs_model.py","engine/OuterPolicy/op_features.py")
    return dict(schema=CAPABILITY,role="BV64-PROGRESS",model=weights,device=device,
                pytorch=str(torch.__version__),batch=ov_labels.BV_BATCH,tf32=False,
                scoring_files={p:sha(REPO/p) for p in files})


def predict(bv,states):
    # Make a shard independent of evaluation order and previous model versions.
    bv.cache.clear()
    rows=[]
    for i in range(0,len(states),ov_labels.BV_BATCH):
        rows.extend(bv.many(states[i:i+ov_labels.BV_BATCH]))
    state,query,spectra=(np.stack(values) for values in zip(*rows,strict=True))
    assert np.isfinite(state).all() and np.isfinite(spectra).all()
    return dict(state=state,query=query,bv=spectra)


def materialize(folder,out,item,bv,identity,public_contract,existing=None,phases=None):
    phases = Counter() if phases is None else phases
    tick=perf_counter()
    receipt,columns=load_l1(folder,item,public_contract)
    phases["L1_columns_s"]+=perf_counter()-tick
    tick=perf_counter()
    for source in receipt["identity"]["inputs"]:
        open_pin(source)
    phases["L0_fingerprint_verification_s"]+=perf_counter()-tick
    bound=dict(public_key=receipt["key"],model=identity)
    name=shard_name(item)
    cache_root=existing if existing is not None else out
    l2=cache_root / f"{name}.prediction.json"
    if l2.exists():
        tick=perf_counter()
        cached=read(l2)
        if cached["identity"]!=bound:
            raise ValueError(f"Stale prediction inventory {name}")
        dynamic=load_arrays(cached["prediction"])
        phases["L2_reads_s"]+=perf_counter()-tick
        hit=True
    else:
        tick=perf_counter()
        states=read(open_pin(receipt["state"]))
        phases["L1_parse_states_s"]+=perf_counter()-tick
        tick=perf_counter()
        dynamic=predict(bv,states)
        phases["prediction_s"]+=perf_counter()-tick
        tick=perf_counter()
        pred_path=out / f"{name}.capability.npz"
        ov_labels.store_arrays(pred_path,dynamic)
        save(out / l2.name,dict(identity=bound,prediction=pin(pred_path)))
        phases["L2_write_s"]+=perf_counter()-tick
        hit=False
    assert np.array_equal(columns["query"],dynamic["query"]),name
    # Graph and target offsets belong to the supervision side. They are never used as BV inputs.
    arrays=columns | dynamic
    path=out / f"{name}.labels.npz"
    tick=perf_counter()
    ov_labels.store_arrays(path,arrays)
    phases["L3_write_s"]+=perf_counter()-tick
    return arrays, hit


def baseline(items,bv,folder):
    counts=[]
    phases=Counter()
    start=perf_counter()
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(source_rows,items[0])
        for i,item in enumerate(items):
            tick=perf_counter()
            rows=pending.result()
            phases["wait_for_L0_s"]+=perf_counter()-tick
            if i+1<len(items): pending=pool.submit(source_rows,items[i+1])
            bv.cache.clear()
            tick=perf_counter()
            arrays,metadata,stats=ov_labels.label(rows,bv,item["role"])
            phases["label_s"]+=perf_counter()-tick
            assert len(metadata)==item["rows"]
            tick=perf_counter()
            compare_fixed(arrays,item)
            ov_labels.store_arrays(folder/f"{shard_name(item)}.labels.npz",arrays)
            phases["audit_write_s"]+=perf_counter()-tick
            counts.append(dict(index=item["index"],role=item["role"],stats=stats,states=len(arrays["state"])))
    return dict(wall_s=perf_counter()-start,rows=counts,phases=phases)


def verify_labels(item,actual,reference):
    assert actual.keys()==reference.keys(),shard_name(item)
    errors={}
    for key in actual:
        if key in {"state","bv"}:
            np.testing.assert_allclose(actual[key],reference[key],**TOLERANCE,err_msg=shard_name(item))
            errors[key]=float(np.max(np.abs(actual[key]-reference[key])))
        else:
            assert np.array_equal(actual[key],reference[key]),(shard_name(item),key)
    return errors


@torch.inference_mode()
def compare_learning(actual,expected,metadata,network,device):
    from op_model import Panel
    def panel(arrays):
        sample=Panel.__new__(Panel)
        sample.data={k:torch.as_tensor(v,device=device) for k,v in arrays.items()}
        sample.device=device
        sample.boss=torch.tensor([t[2]=="Boss" for t in query_lock()],device=device)
        return sample

    candidate,reference=panel(actual),panel(expected)
    ix=torch.arange(len(metadata),device=device)
    left,right=candidate.targets(ix),reference.targets(ix)
    for new,old in zip(left,right,strict=True):
        if new.dtype==torch.bool:
            assert torch.equal(new,old)
        else:
            torch.testing.assert_close(new,old,**TOLERANCE)
    def scores(model):
        return torch.cat([network(*model.inputs(block),main_only=True)[0][:,5].sigmoid() for block in ix.split(256)]).tolist()

    x,y=scores(candidate),scores(reference)
    groups={}
    for i,row in enumerate(metadata):
        if row.get("eligible") or "alt" in row:
            groups.setdefault((row["seed"],row["step"]),[]).append(i)
    for group in groups.values():
        if len(group)>1:
            assert sorted(group,key=lambda i:x[i],reverse=True)==sorted(group,key=lambda i:y[i],reverse=True),group
            observed,=(metadata[i] for i in group if "alt" not in metadata[i])
            ids={i:metadata[i].get("alt",observed["actual"]) for i in group}
            def choose(scores):
                return max(group,key=lambda i:(scores[i],ids[i]==observed["base"],-ids[i]))
            assert choose(x)==choose(y),(observed["seed"],observed["step"])
    return dict(rows=len(metadata),candidate_groups=len(groups),max_action_score_error=max(abs(a-b) for a,b in zip(x,y,strict=True)))


def size(folder):
    return sum(p.stat().st_size for p in folder.glob("*.*") if p.is_file())


def local_labels(folder,item):
    with np.load(folder/f"{shard_name(item)}.labels.npz",allow_pickle=False) as data:
        return dict(data)


def publish_labels(folder,library,items,role):
    index=[]
    for item in items:
        name=shard_name(item)
        receipt=read(library/f"{name}.json")
        index.append(dict(worlds=item["worlds"],rows=item["rows"],records=receipt["training_metadata"],
                          tensors=pin(folder/f"{name}.labels.npz")))
    path=folder/f"labels-{role}.json"
    save(path,dict(query_panel=query_lock(),index=index))
    return path


def check_training_manifest(path,items,device):
    from op_model import Panel

    panel=Panel("train",device,metadata=True,manifest_path=path)
    decisions=sum(item["rows"] for item in items)
    assert panel.rows==decisions
    assert panel.metadata==[r for item in items for r in read(open_pin(item["metadata"]))]
    # One row at each end of each shard tests the multishard offsets and target interface.
    boundary=[]
    offset=0
    for item in items:
        boundary.extend((offset,offset+item["rows"]-1))
        offset+=item["rows"]
    indices=torch.tensor(boundary,device=device)
    assert all(x.shape[0]==len(boundary) for x in (*panel.inputs(indices),*panel.targets(indices)))
    return dict(decisions=decisions,shards=len(items),boundary_decisions=len(boundary),manifest=pin(path))


def check_confirmation(candidate,item,device):
    from op_model import OVProgress
    assert item["role"]=="confirm"
    reference=load_arrays(item["production"])
    errors=verify_labels(item,candidate,reference)
    model_pin=read(OUT/"model-sealed.json")["best"]["Growth"]["file"]
    network=OVProgress(candidate["state"].shape[-1]).to(device).eval()
    network.load_state_dict(torch.load(open_pin(model_pin),map_location=device,weights_only=True)["weights"],strict=True)
    metadata=read(open_pin(item["metadata"]))
    assert any("alt" in row for row in metadata)
    return compare_learning(candidate,reference,metadata,network,device) | dict(error=errors)


def inventory_run(name):
    if not name.isascii() or not name.replace("-","").isalnum():
        raise ValueError(name)
    return ROOT/name


def run(output,manifest,mode="all",source_run="",version="latest",device="cuda",prediction_run=""):
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    ov_labels.BV_BATCH=192 if device=="cuda" else 96
    all_items=list(locked_shards(manifest))
    if mode=="probe":
        all_items=[all_items[0],all_items[-1]]
    items=[item for item in all_items if item["role"]=="train"]
    public_contract=contract()
    if mode=="reuse":
        published=inventory_run(source_run)
        saved=inventory_run(prediction_run) if prediction_run else None
        tick=perf_counter()
        bv,weights=predictor(device,version)
        setup=perf_counter()-tick
        key=model_contract(weights,device)
        phases=Counter()
        hits=0
        start=perf_counter()
        for item in items:
            _,hit=materialize(published/"L1",output,item,bv,key,public_contract,existing=saved,phases=phases)
            hits+=hit
        wall=perf_counter()-start
        comparisons=[]
        for item in items:
            candidate=local_labels(output,item)
            compare_fixed(candidate,item)
            if version in ("best","latest"):
                comparisons.append(verify_labels(item,candidate,local_labels(published/version,item)))
        confirm=all_items[-1]
        witness=check_confirmation(local_labels(published/"confirm",confirm),confirm,device)
        training=check_training_manifest(publish_labels(output,published/"L1",items,"train"),items,device)
        save(output/"result.json",dict(wall_s=wall,weights_setup_s=setup,phases=phases,
            weights=weights,worlds=sum(len(x["worlds"]) for x in items),rows=sum(i["rows"] for i in items),
            neural_rows=bv.misses*10,prediction_shard_hits=hits,static_shards_verified=len(items),
            verification=comparisons,confirmation=witness,training=training))
        return
    if mode not in {"all","probe"}:
        raise ValueError(mode)

    library=output/"L1"
    bv_best,best=predictor(device,"best")
    bv_latest,latest=predictor(device,"latest")
    assert best["sha256"]!=latest["sha256"]
    receipts={}
    receipts["baseline_best"]=baseline(items,bv_best,output/"baseline-best")
    start=perf_counter()
    profiles=[]
    for item in all_items:
        begin=perf_counter()
        original=source_rows(item)
        loaded=perf_counter()-begin
        l1=store_l1(library,item,original,public_contract)
        profiles.append(dict(shard=shard_name(item),seconds=perf_counter()-begin,L0_s=loaded,states=l1["states"],rows=l1["rows"]))
        print("L1",profiles[-1],flush=True)
    receipts["build_L1"]=dict(wall_s=perf_counter()-start,shards=profiles,bytes=size(library))
    for name,bv,weights in (("best",bv_best,best),("latest",bv_latest,latest)):
        key=model_contract(weights,device)
        dest=output/name
        initial_misses=bv.misses
        phases=Counter()
        start=perf_counter()
        for item in items:
            _,hit=materialize(library,dest,item,bv,key,public_contract,phases=phases)
            assert not hit
        receipts[name]=dict(wall_s=perf_counter()-start,bytes=size(dest),weights=weights,phases=phases,
                            neural_rows=10*(bv.misses-initial_misses))
        publish_labels(dest,library,items,"train")
    receipts["baseline_latest"]=baseline(items,bv_latest,output/"baseline-latest")
    phases=Counter()
    start=perf_counter()
    for item in items:
        _,hit=materialize(library,output/"cached-latest",item,bv_latest,model_contract(latest,device),public_contract,
                          existing=output/"latest",phases=phases)
        assert hit
    receipts["cached_latest"]=dict(wall_s=perf_counter()-start,phases=phases)

    item=items[0]
    first_source,*other_sources=item["sources"]
    changed=first_source | {"file":first_source["file"] | {"sha256":"0"*64}}
    for corrupted,claim in ((item | {"worlds":[-1,*item["worlds"][1:]]},public_contract),
                            (item | {"sources":[changed,*other_sources]},public_contract),
                            (item,public_contract | {"schema":"different"})):
        try:
            load_l1(library,corrupted,claim)
        except ValueError as rejected:
            assert "Stale" in str(rejected)
        else:
            raise AssertionError("A mismatched shard was admitted")
    # Repair only the stale shard from its authenticated source. Other shards remain valid.
    start=perf_counter()
    store_l1(output/"rebuilt-shard",item,source_rows(item),public_contract)
    _,hit=materialize(output/"rebuilt-shard",output/"rebuilt-latest",item,bv_latest,model_contract(latest,device),public_contract)
    assert not hit
    receipts["partial_rebuild"]=dict(wall_s=perf_counter()-start,shard=shard_name(item))
    try:
        materialize(library,output/"bad-cache",item,bv_latest,model_contract(latest,device),public_contract,existing=output/"best")
    except ValueError as rejected:
        assert "Stale prediction" in str(rejected)
    else:
        raise AssertionError("A prediction for different weights was admitted")

    verify=[]
    for item in items:
        for name in ("best","latest"):
            new=local_labels(output/name,item)
            old=local_labels(output/f"baseline-{name}",item)
            errors=verify_labels(item,new,old)
            if name=="best":
                archive_errors=verify_labels(item,new,load_arrays(item["production"]))
            else:
                archive_errors=None
                verify_labels(item,new,local_labels(output/"cached-latest",item))
            verify.append(dict(shard=shard_name(item),weights=name,baseline_error=errors,archive_error=archive_errors))
    verify_labels(items[0],local_labels(output/"latest",items[0]),local_labels(output/"rebuilt-latest",items[0]))
    confirm=all_items[-1]
    candidate,_=materialize(library,output/"confirm",confirm,bv_best,model_contract(best,device),public_contract)
    publish_labels(output/"confirm",library,[confirm],"confirm")
    save(output/"result.json",dict(phases=receipts,verification=verify,confirmation=check_confirmation(candidate,confirm,device),
         worlds=sum(len(i["worlds"]) for i in items),decisions=sum(i["rows"] for i in items),device=device,contract=public_contract))
