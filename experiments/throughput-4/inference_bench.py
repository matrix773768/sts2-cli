"""Replay bounded, real public tensor requests against candidate FP32 batchers offline."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
import json
import os
from pathlib import Path
from runpy import run_path
import struct
import subprocess
import sys
from time import perf_counter_ns, process_time_ns, sleep

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ROOT=REPO.parent/"sts2-assets/experiment-logs/throughput-4"
HEADER=struct.Struct("<6I")
TAGS=("JB","B40")


def requests(folder,np):
    capture=folder/"score-tensors"
    rows=[]
    schedule=json.loads((capture/"schedule.json").read_bytes())
    assert schedule
    origin=schedule[0]["arrival_ns"]
    contexts={}
    for path in folder.glob("score-context-*.jsonl"):
        lane=int(path.stem.rsplit("-",1)[1])
        with path.open("rb") as stream:
            for line in stream:
                row=json.loads(line)
                contexts[lane,row["serial"]]=row
    quotes = condition_index(folder) if contexts else {}
    for row in schedule:
        basename=f'{row["model"]}-{row["sample"]:04}'
        packet=(capture/(basename+".packet")).read_bytes()
        code,seq,table_rows,batch,width,groups=HEADER.unpack_from(packet)
        assert TAGS[code]==row["model"] and len(packet)==HEADER.size+64*table_rows+4*batch*width
        table=np.frombuffer(packet,"<f4",count=16*table_rows,offset=HEADER.size).reshape(table_rows,16)
        indices=np.frombuffer(packet,"<i4",offset=HEADER.size+64*table_rows).reshape(batch,width)
        reference=np.frombuffer((capture/(basename+".fp32")).read_bytes(),"<f4")
        assert len(reference)==batch
        context=contexts.get((row.get("lane"),seq))
        if contexts:
            assert context is not None and context["model"]==row["model"]
            same=quotes.get(menu_key(context["model"],context["values"],context["ends"]),())
            if len(same)==1 and same[0] is not None and context["kind"]=="search_menu":
                context=dict(context,recorded_B=same[0])
        rows.append((basename,table,indices,groups,reference,context,row["arrival_ns"]-origin))
    return rows


def menu_key(model, values, ends):
    return model,tuple(values),tuple(tuple(item) for item in ends)


def condition_index(folder):
    """Join only uniquely matched menus to the actual frozen conditional B receipt."""
    answer=defaultdict(list)
    for path in sorted(folder.glob("p00-*.json.gz")):
        proof=json.loads(gzip.decompress(path.read_bytes()))["proof"]
        assert proof["verified"] and proof["invalid"]==0
        model="B40" if proof["entry"]["room"] in ("Elite","Boss") else "JB"
        quotes={row["step"]:row for row in proof["conditional_B"]}
        for choice in proof["queries"]:
            if not isinstance(choice.get("scores"), list):
                continue
            ends=[(o["end"]["hp"],o["end"].get("terminal") is True) for o in choice["options"]]
            answer[menu_key(model,choice["scores"],ends)].append(quotes.get(choice["step"]))
    return answer


def quantiles(data,np):
    return [float(q) for q in np.quantile(data,[.5,.95])] if data else None


def run_mode(device, width_limit, wait_us, rows, nets, np, torch):
    ns=perf_counter_ns
    origin=ns()
    cpu=process_time_ns()
    statuses=defaultdict(Counter)
    times=defaultdict(lambda:defaultdict(list))
    ready=[]
    next_item=0
    peak=0
    witnesses={}
    while next_item<len(rows) or ready:
        elapsed=ns()-origin
        if not ready and next_item<len(rows) and rows[next_item][-1]>elapsed:
            sleep((rows[next_item][-1]-elapsed)/1e9)
            continue
        while next_item<len(rows) and rows[next_item][-1]<=elapsed:
            ready.append(rows[next_item])
            next_item+=1
        peak=max(peak,len(ready))
        oldest=ready[0]
        name=oldest[0].split("-",1)[0]
        compatible=[row for row in ready if row[0].startswith(name+"-")]
        remaining=oldest[-1]+wait_us*1000-elapsed
        if remaining>0 and len(compatible)<width_limit and next_item<len(rows):
            sleep(max(0,min(remaining,rows[next_item][-1]-elapsed))/1e9)
            continue
        batch=compatible[:width_limit]
        picked={b[0] for b in batch}
        ready=[r for r in ready if r[0] not in picked]
        began=ns()
        indices=np.zeros((sum(len(r[2]) for r in batch),max(r[2].shape[1] for r in batch)),dtype=np.int32)
        table=np.concatenate([r[1] for r in batch])
        position=offset=0
        for _,sel,src,*_ in batch:
            next_position=position+len(src)
            np.add(src,offset,where=src!=0,out=indices[position:next_position,:src.shape[1]])
            offset+=len(sel)
            position=next_position
        table,index=torch.from_numpy(table),torch.from_numpy(indices)
        packed=ns()
        groups=max(r[3] for r in batch)
        h2d=d2h=0
        if device=="cuda":
            events=[torch.cuda.Event(enable_timing=True) for _ in range(4)]
            events[0].record()
            gpu_table,gpu_index=table.to(device),index.to(device)
            events[1].record()
            values=nets[name](gpu_table,gpu_index,groups)
            events[2].record()
            pred=values.cpu().numpy()
            events[3].record()
            events[3].synchronize()
            h2d,forward,d2h=(events[k].elapsed_time(events[k+1])*1e6 for k in range(3))
        else:
            pred=nets[name](table,index,groups).numpy()
            forward=ns()-packed
        finished=ns()
        stats=statuses[name]
        summary=times[name]
        stats.update(batches=1,menus=len(batch),candidates=len(pred),busy_ns=finished-began,
                     packing_ns=packed-began,forward_ns=forward,h2d_ns=h2d,d2h_ns=d2h)
        for ident,_,idx,_,reference,context,arrival in batch:
            offset=stats["row_cursor"]
            value=pred[offset:offset+len(idx)]
            stats["row_cursor"]+=len(idx)
            summary["queue"].append((began-origin-arrival)/1e6)
            summary["roundtrip"].append((finished-origin-arrival)/1e6)
            delta=np.abs(reference-value)
            stats["max_abs"]=max(stats["max_abs"],float(delta.max()))
            stats["bit_different"]+=int(reference.tobytes()!=value.tobytes())
            if context is not None:
                ends=context["ends"]
                eligible=[k for k,(hp,terminal) in enumerate(ends) if not terminal or hp>0] or list(range(len(ends)))
                def value_order(prediction):
                    native=iter(prediction.tolist())
                    scores=[hp if terminal else hp-next(native) for hp,terminal in ends]
                    return scores,sorted(eligible,key=scores.__getitem__,reverse=True)
                actual_values,actual=value_order(value)
                reference_values,expected=value_order(reference)
                assert reference_values==context["values"]
                stats[context["kind"]+"_with_public_scores"]+=1
                gap=actual_values[actual[0]]-actual_values[actual[1]] if len(actual)>1 else None
                recorded=context.get("recorded_B")
                if recorded is not None and recorded["quote"] is not None:
                    price=recorded["quote"]
                    old_margin=reference_values[expected[0]]-price
                    new_margin=actual_values[actual[0]]-price
                    assert expected[0]==recorded["chosen"] and (old_margin>1)==recorded["applied"]
                    stats["B_fixed_quote_menus"]+=1
                    stats["B_fixed_quote_gate_changes"]+=int((new_margin>1)!=recorded["applied"])
                    stats["B_fixed_quote_near_1hp"]+=int(abs(old_margin-1)<=1e-4)
            else:
                actual=np.argsort(value,kind="stable")
                expected=np.argsort(reference,kind="stable")
                gap=float(value[actual[1]]-value[actual[0]]) if len(actual)>1 else None
            pick_changed=int(actual[0]!=expected[0])
            if context is not None:
                stats[context["kind"]+"_best_changed"]+=pick_changed
            stats["rank_changed"]+=int(not np.array_equal(actual,expected))
            stats["best_changed"]+=pick_changed
            if gap is not None:
                for tolerance in (1e-6,1e-5,1e-4):
                    stats[f"fallback_{tolerance:g}"]+=int(gap<=tolerance)
                    stats[f"uncovered_flips_{tolerance:g}"]+=int(gap>tolerance)*pick_changed
            if pick_changed and name not in witnesses:
                witnesses[name]=dict(id=ident,expected=reference.tolist(),actual=value.tolist(),
                                     expected_order=list(map(int,expected)),actual_order=list(map(int,actual)))
        assert stats.pop("row_cursor")==len(pred)
    elapsed=(ns()-origin)/1e9
    summaries={}
    for name,stats in statuses.items():
        summaries[name]=dict(stats,mean_width=stats["menus"]/stats["batches"],paced_rps=stats["menus"]/elapsed,
                              service_rps=stats["menus"]*1e9/stats["busy_ns"],
                              **{k+"_p50_p95_ms":quantiles(v,np) for k,v in times[name].items()})
    return dict(config=dict(max_width=width_limit,wait_us=wait_us),models=summaries,witnesses=witnesses,
                wall_s=elapsed,cpu_s=(process_time_ns()-cpu)/1e9,peak_ready=peak,
                device_peak_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None)


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("capture")
    cli.add_argument("device",choices=("cpu","cuda"))
    cli.add_argument("--child",action="store_true")
    args=cli.parse_args()
    assert args.capture.isascii() and args.capture.replace("-", "").isalnum()
    assert (ROOT/"score-stage.json").exists()
    if args.device=="cuda" and not args.child:
        exe=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
        return subprocess.run([exe,"-B","-u",__file__,args.capture,args.device,"--child"]).returncode
    import numpy as np
    import torch
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    rows=requests(ROOT/args.capture,np)
    loader=run_path(str(REPO/"experiments/throughput-0/inference.py"))["models"]
    nets=loader(args.device)
    results=[]
    with torch.inference_mode():
        for row in rows[:8]:
            _,table,idx,groups,*_=row
            nets[row[0].split("-")[0]](torch.tensor(table,device=args.device),torch.tensor(idx,device=args.device),groups)
        if args.device=="cuda":
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        for width,wait in [(1,0),(8,350),(16,350),(32,350),(64,350),(16,1500),(32,1500),(64,1500)]:
            results.append(run_mode(args.device,width,wait,rows,nets,np,torch))
    out=Path(os.environ["THROUGHPUT_OUTPUT"])/"result.json"
    out.write_text(json.dumps(dict(device=args.device,torch=torch.__version__,trace=args.capture,menus=len(rows),
                                   public_context=sum(r[-2] is not None for r in rows),runs=results),allow_nan=False),encoding="utf-8")
    print(args.device,len(rows),"real requests",len(results),"settings")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
