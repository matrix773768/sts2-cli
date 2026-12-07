"""Load frozen official models and exercise the public SpireHost decision stream."""
from hashlib import sha256
import sys
from time import perf_counter, time_ns

from ceiling0_paths import DEPS, OUT, RAW, checked, pin, read, save
from ceiling0_sn import CLR9

ADVISOR=DEPS/"advisor-v1.7.4"
HOSTPY=DEPS/"v2.2/py/spire"
PROBES=(238713,384201,802391)
SCORE_ATOL=1e-6


def library():
    if sys.version_info<(3,11):
        import typing
        from pip._vendor import tomli
        from typing_extensions import Self
        sys.modules.setdefault("tomllib",tomli)
        typing.Self=Self
    sys.path.insert(0,str(ADVISOR/"server"))
    import torch
    torch.set_num_threads(1)
    import spire
    spire.__path__.append(str(HOSTPY))
    from infer import AdvisorEngine, load_model
    return torch,AdvisorEngine,load_model


def weights():
    torch,_,load_model=library()
    models={}
    for version in ("v2.2","v1.1"):
        candidate=read(OUT/("weights-"+version+".json"))
        path=checked(candidate)[0]
        vocab=ADVISOR/"vocab"
        if version=="v1.1":
            vocab=vocab/"v01131"
        t=perf_counter()
        model=load_model(path,device=torch.device("cpu"),vocab_dir=vocab)
        q=model.summary()
        q["parameters"]=sum(p.numel() for p in model.net.parameters())
        q["wall_s"]=perf_counter()-t
        q["vocab_hash"]=f"0x{model.vocab.hash&0xffffffff:08X}"
        q["catalog_hash"]=f"0x{model.catalog.hash&0xffffffff:08X}"
        q["expected_tables"]=model.expected_n_tables
        q["sources"]=[candidate,pin(vocab/"vocab.json"),pin(vocab/"catalog.json")]
        assert q["character"]=="IRONCLAD" and q["weights"]=="ema"
        models[version]=model
        path=OUT/("sn-model-"+version+".json")
        if not path.exists():
            save(path,q)
    return models


def frame_bytes(f):
    assert f.hdraw is None, "Training-only private draw trailer is forbidden"
    return bytes(f.payload)


def configuration(mode,label):
    from spire.host import HostConfig
    root=DEPS/"v2.2/host" if mode=="official9" else DEPS/("v2.2-host-"+mode)
    exe=root/"out/bin/SpireHost/release/SpireHost.dll"
    args=(CLR9,exe,"--serve","--game-dir",root/"game","--vocab-dir",root/"vocab","--max-decisions","180","--turn-cap","35")
    return HostConfig(command=tuple(str(x) for x in args),cwd=str(root),name=label,max_restarts=0,
                      log_path=str(RAW/"sn"/(label+".stderr.log")),start_timeout=30,reset_timeout=30,verify_hashes=True)


def hp(frame):
    from spire.schema import SeatCol, Table
    return int(frame.table(Table.SEATS)[0,SeatCol.HP])


def rownum(frame,row):
    from spire.schema import Table
    return frame.table(Table.ACTIONS)[row].tolist()


def play(model,seed,label,mode,*,tape=None):
    from infer import AdvisorEngine
    from spire.host import HostProcess
    from spire.schema import G, ResetFlag, TerminalReason, Verb

    assert not int(model.reset_flags)&int(ResetFlag.HIDDEN)
    engine=AdvisorEngine.from_loaded_model(model,ux_guard=False,allow_auto_switch=False)
    h=HostProcess(configuration(mode,label))
    entry=None
    potions=0
    rows=[]
    payloads=[]
    previous=-1
    started=perf_counter()
    try:
        f=h.reset(seed,[model.vocab.id("character","IRONCLAD")],10,flags=int(model.reset_flags))
        while not f.is_terminal:
            in_battle=bool(f.gvals[G.IN_COMBAT])
            if not in_battle and entry is not None:
                break
            if in_battle and entry is None:
                entry=hp(f)
            data=frame_bytes(f)
            payloads.append(data)
            assert (f.vocab_hash&0xffffffff)==(model.vocab.hash&0xffffffff)
            assert (f.catalog_hash&0xffffffff)==(model.catalog.hash&0xffffffff)
            z=engine.infer(req_id=len(rows),game=label,frame_bytes=data,prev_action=previous)
            assert z["ok"] and not z["character_mismatch"] and not z["ux_guard_enabled"],z
            choice=z["actions"][0]
            assert not choice["banned"]
            move=choice["row"]
            assert max((a["prob"] for a in z["actions"] if not a["banned"]),default=-1)==choice["prob"]
            action=rownum(f,move)
            if in_battle:
                potions+=action[0]==Verb.USE_POTION
            record=dict(decision=f.step_id,row=move,binding=action,combat=in_battle,
                        frame_sha=sha256(data).hexdigest(),kind=int(f.gvals[G.KIND]),response=z)
            if tape is not None:
                expected=tape[len(rows)]
                assert rownum(f,expected["row"])==expected["binding"],("independent native action binding",len(rows),expected["binding"],action)
                record["expected_row"]=expected["row"]
                move=expected["row"]
            rows.append(record)
            f=h.step(move)
            previous=move
        terminal=frame_bytes(f)
        lived=not f.is_terminal and entry is not None
        status="native_win" if lived else ("native_death" if f.gvals[G.TERMINAL_REASON]==TerminalReason.DEATH else "unresolved")
        return dict(status=status,entry_hp=entry,hp=hp(f),potions=potions,
                    rows=rows,combat_actions=sum(r["combat"] for r in rows),final=sha256(terminal).hexdigest(),
                    wall=perf_counter()-started),payloads,terminal
    finally:
        h.close()


def run(mode):
    models=weights()
    if mode=="weights":
        return
    model=models["v2.2"]
    root=RAW/"sn"/"official-pilot"/str(time_ns())
    root.mkdir(parents=True,exist_ok=True)
    results=[]
    for i,seed in enumerate(PROBES):
        label=f"{mode}-{i}-{root.name}"
        try:
            first,a,end=play(model,seed,label,mode)
            out=root/(label+".json.gz")
            save(out,dict(first=first,frames=[s.hex() for s in a],final=end.hex()))
            replay,b,end_b=play(model,seed,label+"-cold",mode,tape=first["rows"])
            assert (first["status"],first["hp"],first["potions"])==(replay["status"],replay["hp"],replay["potions"])
            from spire.schema import H, WORD
            def body(data):
                at=int(H.HOST_US)*WORD
                return data[:at]+data[at+WORD:]
            public_equal=sum(body(v)==body(w) for v,w in zip(a,b,strict=True))
            differences=[]
            changes=0
            for x,y in zip(first["rows"],replay["rows"],strict=True):
                pp={v["row"]:v["logit"] for v in x["response"]["actions"]}
                qp={v["row"]:v["logit"] for v in y["response"]["actions"]}
                differences.extend(abs(pp[k]-qp[k]) for k in pp)
                changes+=x["row"]!=y["row"]
            maxerr=max(differences,default=0)
            z=dict(seed=seed,verified=public_equal==len(a) and body(end)==body(end_b) and changes==0 and maxerr<=SCORE_ATOL,
                   raw_frame_equals=sum(v==w for v,w in zip(a,b,strict=True)),public_frame_equals=public_equal,
                   ignored_header_fields=["HOST_US"],
                   changes=changes,mode=mode,status=first["status"],hp=first["hp"],entry_hp=first["entry_hp"],
                   potions=first["potions"],actions=first["combat_actions"],wall=first["wall"],replay_wall=replay["wall"],
                   score_atol=SCORE_ATOL,max_logit_diff=maxerr,encode_ms=sum(x["response"]["encode_ms"] for x in first["rows"]),
                   infer_ms=sum(x["response"]["infer_ms"] for x in first["rows"]),scored=len(first["rows"]))
            save(out,dict(first=first,independent=replay,frames=[s.hex() for s in a],final=end.hex(),
                          replay_frames=[s.hex() for s in b],replay_final=end_b.hex()))
            results.append(dict(z,physical=pin(out)))
        except Exception as exc:
            import traceback
            err=root/(label+"-error.txt")
            err.write_text(traceback.format_exc(),encoding="utf8")
            results.append(dict(seed=seed,status="official_host_refused_or_failed",verified=False,error=repr(exc),log=pin(err)))
    save(OUT/("sn-play-"+mode+".json"),dict(scope="v0.114.0 separate native controls",paired_5c=False,records=results))
    print("SN official environment",mode,[(z["status"],z["verified"]) for z in results],flush=True)


if __name__=="__main__":
    run(sys.argv[1])
