"""Render a review list from the reconciled catalog. No executable cleanup instructions."""
from rp_catalog5 import *
from rp_tables5 import read_ref
BACK="../experiments/outer-replay-5/results/storage"
def show(v):
    return f"{v/1e9:,.3f}"


def short(p):
    return p.replace("sts2-assets/experiment-logs/","LOG/").replace("sts2-assets/","ASSET/").replace("|","\\|")


def load_csv(name):
    with (BOOKLET/(name+".csv")).open("r",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def render():
    f=gate(30000000,False)
    clock=now().isoformat(timespec="seconds")
    d=read(FINAL)
    view=read(BOOKLET/"review.json")
    assert view["snapshot"]==pin(FINAL)
    for name,h in view["listings"].items():
        assert sha(BOOKLET/name)==h
    water=read(PROJ)
    groups=load_csv("groups")
    roots=load_csv("roots")
    types=load_csv("types")
    cred=read(SOURCE)
    trees=read_ref(d["other_trees"])
    candidates=load_csv("candidates")
    guards=load_csv("protected")
    copies=read_ref(d["duplicates"])
    assert not copies["errors"] and len(d["index"])==len(candidates)+len(guards)
    code=d["codes"]
    logical=sum(int(t["逻辑字节"]) for t in candidates if t["级别"]=="C")
    assert code["C"]>logical
    now_local=code["A"]+code["B"]
    total=now_local+code["C"]
    gap=150_000_000_000-total
    assert gap>0 and total==sum(int(t["分配字节"]) for t in candidates)
    assert [int(t["分配字节"]) for t in candidates]==sorted([int(t["分配字节"]) for t in candidates],reverse=True)
    stable=["# 全部条件候选，按去重占用降序排列","",
         "勾选仅代表待讨论。每个 ID 精确对应一组文件，目录中还可能有其他级别的记录。先查 [CSV](candidates.csv) 与 [保护表](protected.csv)。",""]
    for x in candidates:
        g=d["index"][x["稳定ID"]]
        stable.append(f'- [ ] `{g["id"]}` · {g["physical"]/1e9:.6f} GB · `{short(g["group"])}` · {g["files"]:,} 个文件')
    write(BOOKLET/"choices.md",("\n".join(stable)+"\n").encode())
    lines=[f"""# OUTER-REPLAY-5 项目存储盘点

**只读盘点完成。删除 0，迁移 0，压缩旧资产 0。** 启动前存量按卷和文件 ID 去重后测得 **{show(d['totals']['physical'])} GB**。不依赖外部迁移的候选共 **{show(now_local)} GB**，其中只有 {show(code['A'])} GB 已验证可重建。加上必须先归档并验证恢复的 C，条件总量为 **{show(total)} GB**，距 150 GB 仍差 **{show(gap)} GB**。尚未满足全部条件时，实际可支配的新增空间为零。

| 累计范围 | 条件净释放 GB | 满足条件后可用 GB | 必要条件 |
|---|---:|---:|---|
| A | {show(code['A'])} | {show(f+code['A'])} | 重查活动进程、源码锁和产物哈希 |
| A + B | {show(now_local)} | {show(f+now_local)} | 用户确认引用路径，逐文件比对保留副本并完成恢复演练 |
| A + B + C | {show(total)} | {show(f+total)} | 另备外部空间，归档后全量校验与恢复 |

按北京时间 `{clock}` 的实测卷余量 {show(f)} GB 作加法估计，未预扣未来新写入。封存时的最终余量另见[研究结果](outer-replay-5-results.md)。容量均为十进制文件分配量，未假设压缩收益或可回收的目录、MFT、卷快照和其他元数据。只有用户另行批准后才考虑操作。

### 最大的条件候选

[全部 {len(candidates):,} 组勾选清单]({BACK}/choices.md) · [UTF-8 候选 CSV]({BACK}/candidates.csv) · [单列保护表]({BACK}/protected.csv) · [关键资产核验]({BACK}/critical.csv)

按物理占用降序展示前 15 组。**每个 ID 只涵盖命中规则的文件。不可整目录操作。** LOG 表示 `PROJECT/sts2-assets/experiment-logs`，ASSET 表示 `PROJECT/sts2-assets`，PROJECT 为当前仓库的父目录。

| 待审 | 稳定 ID | 归属 | 文件数 | 占用 GB | 类型 |
|---|---|---|---:|---:|---|"""]
    kinds=dict(stdout="历史日志",research="测量与训练数据",features="特征数据",duplicate="独立副本",rebuilt="可重建库")
    for row in candidates[:15]:
        z=d["index"][row["稳定ID"]]
        lines.append(f'| ☐ | `{z["id"]}` | `{short(z["group"])}` | {z["files"]:,} | {show(z["physical"])} | {kinds[z["category"]]} |')
    lines.append(f"""
## 覆盖、边界与校验

扫描范围为 99 个明确定义的项目目录及 517 个项目顶层文件，分 100 片，涵盖六个 Git 工作树。项目以外的用户目录未扫描。剔除了本轮新实验和本轮资产，按路径逐个只读观测，未创建系统快照。6 个文件在开工后有变动，约 0.00026 GB，全部保留。统计总量约比 300 GB 的初估多 {show(d["totals"]["physical"]-300_000_000_000)} GB。机器只有一个命中的 NTFS 卷 `6602bf33`，未报告块克隆能力。

- 原始名称 {water["measured"]["names"]:,}，不消除硬链接时逻辑量 {show(water["measured"]["logical_including_aliases"])} GB。6 组共 36 个硬链接名称合并为 6 个物理文件，最终 {water["measured"]["files"]:,} 个文件，逻辑量 {show(water["measured"]["logical"])} GB，实际分配 {show(water["measured"]["physical"])} GB。链接组全部归 P，净释放下界为零。
- 文件以卷序号和 NTFS 文件 ID 标识，物理字节读 FileStandardInfo。属性、分配粒度或共享语义不确定的 {water["measured"]["unknown"]:,} 字节不计入候选。该部分按 0 至 {water["measured"]["unknown"]:,} 字节单列，依赖与空间边界不明时保留。候选上下界相同表示通过全部条件后的已知文件分配量，未完成外部归档时 C 的无条件下界为 0。
- 10 个过长路径已通过直接的 NTFS 路径补扫，增加 20 个文件。仅余 `sts2-cli/logs/inf1` 下 8 个重解析点，未跟随，目标大小未知，贡献按零计。没有跨目录追踪到其他用户数据。
- 依赖索引读了 {cred["metadata"]:,} 份配置及清单、{cred["scripts"]:,} 个脚本和文档，抽出 {cred["linked"]:,} 个资产路径，复核 {len(cred["checks"])} 个关键哈希。跨六棵工作树还核对 {len(trees["files"]):,} 个跟踪文件，含从本地 Git 补读的 {len(trees["from_index"]):,} 个稀疏检出对象。这两项有交集。静态路径检索不能排除动态拼接，线索数为零不表示没有依赖。
- 保护集合优先涵盖 `configs/rep-battle-official.json`、正式后端、RP2 stage2 的采集与 proof3、RP0 至 RP4 的轨迹与父代、原局胜路和确认折、唯一模型、训练事务与恢复索引、工作树和当前构建。受保护的权重不能由索引或散列替代。全程禁止清理，活动检查只涉及本项目。此次盘点结果没有用于给研究任务增加可用预算。

| 层级 | 组数 | 文件数 | 逻辑 GB | 占用 GB | 条件释放字节 |
|---|---:|---:|---:|---:|---:|""")
    for k in "ABCP":
        rows=[v for v in d["index"].values() if v["grade"]==k]
        lines.append(f'| {k} | {len(rows):,} | {sum(r["files"] for r in rows):,} | {show(sum(r["logical"] for r in rows))} | {show(code[k])} | {(code[k] if k!="P" else 0):,} |')
    lines.append(f"""
## 分级和恢复条件

1. **A** 仅限 OUTER-SEARCH-0 已封存目录的 44 个 Cargo 中间库。58 个待查文件中有 44 个与新目标树在同一编译器指纹、同一 Cargo.lock 下独立生成的文件内容相同，外部清单未引用。保留源码、锁文件、历史程序、当前程序和未证明可重建的产物。
2. **B** 有 {view["verified"]["B"]:,} 个冗余文件，对应 {view["retained_for_copies"]:,} 个保留原件。先按同后缀、同长度筛选至少 192 KiB 的文件，排除正式程序、工作树和唯一模型等保护对象。首轮在 {copies["distinct_groups"]:,} 个可比尺寸组内做首尾检查和全文核验，第二轮补完受读取配额影响的尺寸组并用长路径复核 41 个异常。{len(copies["full"]):,} 个内容等价组有独立物理文件，最终仅采用逐字节长度和完整 SHA-256 一致、保留端明确落在 P 的冗余子集。原件与副本在同一个卷上，不能视为异地备份。恢复时先按原路径在隔离树复原并实际启动对应只读校验，再由用户确认路径兼容性。
3. **C** 需先提供至少 {show(logical)} GB 的未压缩内容空间。按当前文件布局估计需约 {show(code["C"])} GB，另留清单、权限与试恢复空间。先冻结相关任务，制作逐文件相对路径、长度、权限、时间、SHA-256 清单，核对现有依赖，完整复制至外部卷并全量复读。隔离还原对应目录，运行原读取器、加载父链并核对记录数与签名。只有确认原实验可恢复，且独立审核通过，才讨论本地移出。任何一步失败都保留本地原件。
4. **P** 保留 {show(code["P"])} GB。仅独立证明和恢复证据就有 {show(d["category"]["P"]["evidence"])} GB，事务、模型和相关环境 {show(d["category"]["P"]["transaction"])} GB，RP 历史专列 {show(d["category"]["P"]["replay"])} GB。早期 dc2b 有中断和取消的训练任务，部分 NPZ 虽名为缓存，恢复脚本会核对并重用，不能按普通缓存估计。另有保留原件、Git 与待核工具。若把其余 P 全部保留，达到目标仍缺 {gap:,} 字节。

## 容量瀑布

按根、实验组和文件类型分别核账。不同表描述的是同一批文件，不应跨表相加。完整 [卷]({BACK}/volumes.csv)、[根]({BACK}/roots.csv)、[实验组]({BACK}/groups.csv)、[类型]({BACK}/types.csv) 和 [原因]({BACK}/categories.csv) 均可逐项追溯。
""")
    for heading,rows in [("前十个项目根",roots[:10]),("最大 30 个互斥实验组或目录",groups[:30]),("文件类型",types)]:
        lines.extend(["### "+heading,"","| 范围 | 逻辑 GB | 占用 GB | A+B GB | C GB | P GB |",
                     "|---|---:|---:|---:|---:|---:|"])
        for t in rows:
            value=lambda k:int(t.get(k) or 0)
            lines.append(f'| `{short(t["group"])}` | {show(value("logical"))} | {show(value("physical"))} | {show(value("A")+value("B"))} | {show(value("C"))} | {show(value("P"))} |')
        lines.append("")
    lines.append(f"""## 本机追溯

`LOG/outer-replay-5/night/storage/local.csv` 存放绝对路径定位表。`catalog.json.gz` 提供根路径、字段和内容哈希，`final.jsonl.gz` 按稳定 ID 逐文件列出卷号、文件 ID、链接、别名、属性、大小、末写和可验证副本。机器绝对路径和完整逐文件索引只留在本机。以下命令在仓库根目录只读展示一个分组的首条记录，不会执行清理。

```powershell
python -B experiments/outer-replay-5/rp_locate5.py A-ed147b0a1be6 --limit 1
```

清单校验入口见 [review.json]({BACK}/review.json)。本机逐文件索引 SHA-256 为 `{view["detail"]["sha256"]}`。类别及副本关系已逐文件与原始分片对账，不能直接对目录总额应用某个清理级别。""")
    print(write(REPO/"docs/outer-replay-5-storage.md",("\n".join(lines)+"\n").encode()),flush=True)


if __name__=="__main__":
    render()
