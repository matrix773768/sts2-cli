"""Review-only inventory catalog. Creates no operation against any indexed object."""
from rp_classify5 import *
from rp_tables5 import table,small,write,RESULTS
import io,csv

FINAL=CONTROL/"final.json.gz"
CATALOG=CONTROL/"catalog.json.gz"
BOOKLET=RESULTS/"storage"

LABEL={
 "rebuilt":"旧 Cargo 中间库已在新目标树独立重建，逐字节相同且不在外置索引内",
 "duplicate":"不同文件 ID，重读大小和 SHA-256 一致，另留原件",
 "features":"已停产实验的编码与特征数据，可能被历史训练读取",
 "research":"历史训练、开发测量或诊断记录，复盘需原数据",
 "stdout":"历史进程日志，可能保留故障上下文",
 "links":"多链接一律保留，未假设所有入口可同时移除",
 "uncertain":"分配粒度、属性或身份不确定",
 "recent":"开工后变动或局部扫描缺口",
 "direct":"正式或当前复演链直接引用，或副本核查异常",
 "retained":"留作内容核验的完好原件",
 "git":"版本库及工作树控制文件",
 "foundation":"共用引擎、权重、原始轨迹或基础资产",
 "replay":"RP0 至 RP4 采集器、证明器、轨迹、父代与复验数据",
 "active_bank":"仍有依赖或证据不全的资产库",
 "workspace":"关联工作区的源码、配置、本地索引及其他工作文件",
 "tools":"外置工具、实验工作区、环境或依赖有待核验",
 "transaction":"模型、父链、事务、环境或训练恢复资源",
 "evidence":"证明、见证、确认、独立盲测或恢复证据",
 "empty":"没有独立分配的可计量空间",
 "compiler_pending":"中间文件缺少可独立复现的证据",
 "unresolved":"未充分排除直接依赖或无法判明用途"}
RESTORE={
 "A":"对照 regenerated 的源锁、编译器及新树哈希，重查活动与外置引用，独立重建且原程序校验通过",
 "B":"复读两份 SHA-256 与文件 ID，确认路径消费者，在隔离树按原相对路径恢复并验证实际读取",
 "C":"先获外置容量，保存路径、时间、权限及逐文件 SHA-256，全量回读，隔离恢复并按原清单验收后再确认",
 "P":"保留原位，依赖未解或缺少可验证替代项，不纳入释放量"}
RISK={"A":"低，可能增加重建时间","B":"中，路径与副本需用户确认","C":"高，尚无经核验的外部备份","P":"保留或待核"}
KEEP={"A":"原源码与锁文件、封存二进制及新构建对照","B":"另存原件见本机逐文件索引的 copy 栏",
      "C":"保留索引及全部依赖，外部副本尚未建立","P":"本机原件"}
COLS=["稳定ID","实验或项目","定位目录","卷序号","文件数","名称数","逻辑GB","去重占用GB","条件下界GB","上界GB",
      "级别","理由","末写北京时间","活动情况","保留副本与依赖","重建或恢复核验","风险","顺序",
      "逻辑字节","分配字节","相关索引数","恢复引用","脚本线索","示例相对路径"]
def gb(v):
    return f"{v/10**9:.9f}"


def time_local(t):
    return dt.datetime.fromtimestamp(t,START.tzinfo).isoformat(timespec="seconds")


def filtered_name(path):
    if not path or path=="top":
        return "项目顶层"
    return path.split("/")[-1]


def record(r,src,absolute=False):
    grade,tag=r["grade"],r["category"]
    group=r["group"]
    path=group if group!="top" else "."
    locate=(str(SCOPE/path) if absolute else "PROJECT/"+path)
    alloc=r["physical"]
    rest=src["external"].get(group,[])
    clues=src["consumers"].get(group,[])
    hint=src["references"].get(group,[])
    refs="、".join(hint[:3])
    if not refs and rest:
        refs="/".join(rest[0].split("/")[-2:])
    keep=KEEP[grade]+("，核对 "+refs if refs else "")
    active="无本轮生产，恢复前重查占用"
    if grade=="P":
        active="保留，可能活跃或未排除依赖"
    amount=alloc if grade!="P" else 0
    return dict(zip(COLS,[r["id"],filtered_name(group),locate,r["volume"],r["files"],r["names"],gb(r["logical"]),
              gb(alloc),gb(amount),gb(amount),grade,LABEL[tag],time_local(r["last"]),active,keep,RESTORE[grade],RISK[grade],
              dict(A=1,B=2,C=3,P=0)[grade],r["logical"],alloc,src["counts"].get(group,0),
              len(rest),len(clues),r["example"]],strict=True))


def bucket_rows(d):
    return [dict(group=k,**v) for k,v in sorted(d.items(),key=lambda kv:(-kv[1]["physical"],kv[0]))]


def csv_bytes(rows):
    out=io.StringIO(newline="")
    f=csv.DictWriter(out,rows[0],lineterminator="\n")
    f.writeheader()
    f.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def catalog():
    gate(870000000)
    src=read(SOURCE)
    d=read(FINAL)
    assert not d["preview"] and d["dependencies"]==pin(SOURCE)
    tree=read(open_pin(d["other_trees"]))
    for group,clues in tree["consumers"].items():
        src["consumers"][group]=sorted(set(src["consumers"].get(group,[]))|set(clues))
    for group,readers in tree["sensitive"].items():
        src["external"][group]=sorted(set(src["external"].get(group,[]))|set(readers))
    index=d["index"]
    dec=read(PROJ)
    for field in ("duplicates","regenerated","breakdown"):
        open_pin(d[field])
    kept=set()
    copied=set()
    tallies={k:defaultdict(Counter) for k in ("volumes","roots","groups","types","grades","categories")}
    count=Counter()
    sizes=Counter()
    all_size=Counter()
    copy_refs=Counter()
    dup=read(COPIES)
    built=read(CACHE_PROOF)["files"]
    cases=Counter()
    aliases=Counter()
    for i,items in enumerate(dup["full"].values()):
        kept.update(items)
    pos=0
    with gzip.open(open_pin(d["files"]),"rb") as f:
        for line in f:
            pos+=1
            if pos%100000==0:
                gate(300000000)
            code,loc,v,uid,n,l,b,a,t,also,copy=orjson.loads(line)
            item=index[code]
            group=item["group"]
            grade=item["grade"]
            typ=kind(loc)
            assert buckets(loc)[0]==group
            if grade!="P":
                assert n==1 and b>0 and not b%4096 and not a&0x4a00 and t<START.timestamp()
                assert uid.strip("0") and not also
                assert not loc.startswith(("sts2-assets/experiment-logs/outer-replay-","sts2-assets/checkpoints/","sts2-assets/engine-builds/"))
                assert loc not in src["paths"] and loc not in src["checks"] and loc not in tree["paths"]
            if grade in ("B","A"):
                h,other=copy
                assert other!=loc and len(h)==64
                if grade=="B":
                    assert other in dup["full"][h] and loc in dup["full"][h]
                    copy_refs[other]+=1
                    copied.add(loc)
                else:
                    assert built[loc]["copy"]==other and built[loc]["sha256"]==h
                cases[grade]+=1
            else:
                assert copy is None
            if loc in kept:
                aliases[loc]=grade
            count[code]+=1
            sizes[code]+=b
            all_size[code]+=l
            for dimension,key in (("volumes",v),("roots",group.split("/")[0]),("groups",group),
                                  ("types",typ),("grades",grade),("categories",item["category"])):
                r=tallies[dimension][key]
                r["files"]+=1
                r["names"]+=1+len(also)
                r["logical"]+=l
                r["physical"]+=b
                r[grade]+=b
    assert set(count)==set(index)
    assert all(aliases[loc]=="P" for loc in copy_refs)
    assert not set(copy_refs).intersection(copied)
    assert all(r["files"]==count[i] and r["physical"]==sizes[i] and r["logical"]==all_size[i] for i,r in index.items())
    for met in ("logical","physical","files","names"):
        assert all(sum(x[met] for x in rows.values())==dec["measured"][met] for rows in tallies.values())
    for k in ("types","roots","groups"):
        assert all(dec[k][group]==q["physical"] for group,q in tallies[k].items())
    sorted_index=sorted(index.values(),key=lambda x:(-x["physical"],x["id"]))
    public=[record(r,src) for r in sorted_index]
    machine=[record(r,src,True) for r in sorted_index]
    for name,rows in tallies.items():
        table("storage/"+name,bucket_rows(rows))
    table("storage/candidates",[r for r in public if r["级别"]!="P"],COLS)
    table("storage/protected",[r for r in public if r["级别"]=="P"],COLS)
    table("storage/critical",[dict(file=k,hash_ok=v) for k,v in sorted(src["checks"].items())])
    write(CONTROL/"local.csv",csv_bytes(machine))
    paths=read(DEST/"scope.json")
    assert Path(paths["root"])==SCOPE
    meta=dict(snapshot=pin(FINAL),detail=d["files"],machine=pin(CONTROL/"local.csv"),
        verified=cases,retained_for_copies=len(copy_refs),fields="id path volume file_id nlink logical allocated attributes modified aliases copy".split(),
        root=str(SCOPE),verify=now().isoformat(),listings={f.name:sha(f) for f in BOOKLET.glob("*.csv")})
    public_meta={k:v for k,v in meta.items() if k!="root"}
    public_meta.update(summary=d["totals"],codes=d["codes"],gaps=len(d["gaps"]),counts=Counter(x["grade"] for x in sorted_index),
        protect=pin(SOURCE),duplicates=pin(COPIES),regenerated=pin(CACHE_PROOF),complete=pin(DEST/"complete.json"),
        extended=d["extended"],worktrees=d["other_trees"])
    print(d["codes"],cases,meta["retained_for_copies"],len(public),flush=True)
    print(put5(CATALOG,meta))
    print(small("storage/review.json",public_meta))


if __name__=="__main__":
    catalog()
