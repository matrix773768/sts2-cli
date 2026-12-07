"""Summarize and seal only the small CEILING-0 engineering experiment."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
import json
from statistics import fmean
from time import time

from ceiling0_paths import ASSET, CLOCK, DEPS, HERE, OUT, P5C, RAW, REPO, checked, cutoff, pin, read, save
from loop_archive import job_stats, refs_in

RESULT="m1-rep-16-ceiling-0-results.md"


def table(lines,head,rows):
    lines.extend(["","| "+" | ".join(head)+" |","|"+"|".join("---" for _ in head)+"|"])
    lines.extend("| "+" | ".join(map(str,row))+" |" for row in rows)


def event(ref):
    s=checked(ref)[1].decode("utf8",errors="replace")
    return json.JSONDecoder().raw_decode(s[s.index("{"):])[0]


def render(receipts,jobs,dependencies):
    origin=receipts["source"]
    replay=receipts["jb"]
    replay_live=receipts["jb-live"]
    loss=receipts["boss-loss-roots"]
    roots=receipts["roots"]
    compatible=receipts["compatibility"]
    direct=receipts["sn-play-advisor9"]["records"]
    stock=receipts["sn-play-official9"]["records"]
    sdk=receipts["sn-host-advisor9"]["steps"]
    audit=event(sdk["audit"]["log"])
    leak=event(sdk["leak"]["log"])
    sn_old=receipts["sn-model-v1.1"]
    sn_new=receipts["sn-model-v2.2"]
    cs=receipts["cs"]
    admission=receipts["cs-admission"]
    model_ok=sum(r["verified"] for r in direct)
    pilot_notes=roots["native_public_invariance"]
    lines=["# REP-16-CEILING-0 · 外部战斗基准接入与验收","",
           "**当前 5C 的 Boss 入口恢复已通过。三方严格同根评测尚未就绪。** "
           f"JB 可在 v0.113.0 恢复 {loss['matches']['private_equal']:,} 场历史失败 Boss 的物理状态。"
           f"SpireNet v2.2 在独立 v0.114.0 公开环境通过 {model_ok} 场验收。"
           f"CombatSolver 在独立 v0.113.1 宿主通过 {sum(r['status']=='verified_native_win' for r in cs['records'])} 条原生胜路核验。","",
           "## 5C 物理入口与 JB"]
    table(lines,("第一幕 Boss","5C JB 胜","5C JB 死亡","本轮固定先导"),[
        (k,origin["strata"][k+"/1"],origin["strata"][k+"/0"],"两胜两负")
        for k in sorted({key.split("/")[0] for key in origin["strata"]})])
    lines.extend(["",f"4,096 个 A 臂开局中有 {origin['roots']:,} 个已结算 Boss。"
                  "原有一次收集失败、一次截断及 326 次 Boss 前死亡单列。"
                  "入口由原种子和 Boss 前完整物理动作带定位。原 5C 的冷重放账本逐场核对入口楼层、"
                  "遭遇、初始 HP、完整战斗动作带和最后一步。","",
                  f"{replay['counts']['verified']:,}/{replay['checked']:,} 场恢复后按原动作执行并独立对账，"
                  f"包括全部 {replay['failures_replayed']:,} 场失败及 12 场成功。"
                  f"另用冻结 J-B-2048、U5313、O96 重新选择，{replay_live['identical']}/{replay_live['records']} "
                  "个先导的实际动作、耗药及真实结算一致。","",
                  f"两次从头执行原生前缀后，{loss['matches']['private_equal']}/{loss['roots']} 个失败根的私有快照摘要一致，"
                  f"{loss['matches']['draw_equal']} 个有序抽牌区一致。快照含牌实例、物理抽牌顺序、原生 RNG 状态与待选，"
                  "另有独立公开帧。快照诊断字段保存 Rust 状态，跨引擎可加载的 CS 根格式仍待实现。","",
                  f"历史索引 {origin['elapsed']:.2f} 秒，800 场双路复放整机 {replay['wall']:.2f} 秒，"
                  f"788 根双冷恢复 {loss['wall']:.2f} 秒，24 个先导实际重搜 {replay_live['wall']:.2f} 秒。","",
                  "## SpireNet 版本和协议"])
    table(lines,("权重","官方游戏","版本步","参数","RESET flags","词表 / 目录","期望表数"),[
        (v,game,m["version"],f'{m["parameters"]:,}',m["tokenizer"]["reset_flags"],m["vocab_hash"]+" / "+m["catalog_hash"],m["expected_tables"])
        for v,game,m in (("v2.2","v0.114.0",sn_new),("v1.1","v0.113.1",sn_old))])
    lines.extend(["","v2.2 的铁甲战士使用 ironclad_control_v2 与冻结 EMA。v1.1 的铁甲战士为 4.18 M 参数旧网络。"
                  "两者均由 SpireAdvisor v1.7.4 推理层使用 weights_only 和 strict state dict 实际加载，"
                  f"单线程 CPU 冷加载分别为 {sn_new['wall_s']:.3f} 与 {sn_old['wall_s']:.3f} 秒。"
                  "正式 Rust 环境为 v0.113.0。官方宿主会校验其目标游戏程序集，旧 .113.1 发布端同样是不同版本。"
                  "v1.1 已验证权重与词表兼容加载，历史宿主仍需配套 v0.113.1 原版本地化包和完整观察对账。"
                  " [v2.2 发行](https://github.com/YuuLuo/spirenet/releases/tag/v2.2) · "
                  "[v1.1 发行](https://github.com/YuuLuo/spirenet/releases/tag/v1.1)","",
                  f"未改的 v2.2 Host 对发布 flags 拒绝 {sum(not r['verified'] for r in stock)}/{len(stock)} 次。"
                  "源代码最高支持 Calc4，缺少位 25/26 及表 27–31。"
                  "独立实验宿主复制 Advisor v1.7.4 校验表中 35 个公开编码相关源文件，"
                  "让 Headless RESET 接受两个已经实现的选项。使用原版 v0.114.0 游戏和 CoreCLR 9.0.7。"
                  "游戏规则、权重和选路未改。早期 .NET 10 构建能编译，其运行时被原 Host 拒绝。"
                  " [官方 Advisor 发行](https://github.com/YuuLuo/spire-advisor/releases/tag/v1.7.4)","",
                  "### 公平性与官方公开动作流","",
                  f"移植宿主的官方泄漏测试抽查 {leak['probes']} 个帧，"
                  f"测试工具报告 {'通过' if leak['ok'] else '失败'}，恢复失败 {leak['not_restored']}。"
                  f"官方静态审计、协议及快速泄漏套件通过 {len(audit['cases_passed']) if isinstance(audit['cases_passed'],list) else audit['cases_passed']} 项。"
                  f"项目原生 v0.113.0 的 {roots['coverage']} 个公开根中，"
                  f"{pilot_notes['order_changed']} 个确实改变未知抽牌顺序、{pilot_notes['rng_changed']} 个确实改变随机状态，"
                  "公开观察逐字节保持一致。SN 未接收这些根的私有快照。","",
                  "官方同版本正对照从三局公开起点进入首场真实战斗，关闭 Advisor 的界面干预和自动换模，"
                  "使用冻结 CPU FP32 贪心评分。冷进程复放原动作，逐行复验绑定、公开帧和合法评分。"
                  "全帧比较只排除 HOST_US 计时字。未启用批量及 BF16。"])
    table(lines,("官方 v0.114.0 控制世界","原生终局","入口→结算 HP","耗药","战斗动作","评分菜单","整场秒","冷重放秒","最大 logit 差"),[
        (r["seed"],r["status"],f"{r['entry_hp']}→{r['hp']}",r["potions"],r["actions"],r["scored"],f'{r["wall"]:.2f}',
         f'{r["replay_wall"]:.2f}',r["max_logit_diff"]) for r in direct if r["verified"]])
    count=sum(r.get("scored",0) for r in direct)
    if count:
        enc=sum(r.get("encode_ms",0) for r in direct)/count
        net=sum(r.get("infer_ms",0) for r in direct)/count
        lines.extend(["",f"共 {count} 个评分菜单，编码约 {enc:.2f} ms/菜单，前向约 {net:.2f} ms/菜单。"
                      "整场墙钟含官方宿主启动、公开开局决策和首战结算。"])
    lines.extend(["","### v0.113.0 目标桥接限制","",
                  "当前原生侧能恢复 HP、最大 HP、能量、格挡、牌组、手牌与费用、牌区、"
                  "已知牌顶牌底、未知多重集、敌人及公开意图、遗物药水、能力计数、局外公开路线和合法菜单。"
                  "现有 JSON 投影没有可交给模型的官方 32 表二进制编码。动作编号还要逐行对齐卡实例、目标、药水槽和原生待选。"
                  "Calc5/Calc6 的可达性和机制字段必须在目标规则版本中复验，当前覆盖不足以评分。"])
    table(lines,("类别","v0.113.1 词条","v0.114.0 词条","新增/移除/移槽","24 根名称已识别","非文本目录变化"),[
        (k,v["old"],v["new"],f'{v["added"]}/{v["missing"]}/{v["moved"]}',
         compatible["root_names"][k]["native"],compatible["root_names"][k]["nontext_changes"])
        for k,v in compatible["categories"].items() if k!="verb"])
    lines.extend(["","先导中的 Motif 稀有度由 Uncommon 变为 Rare。药水和能力还增加了目录文字，"
                  "六种 Boss 在这两份静态目录中的遭遇条目一致。目录一致无法验证原生钩子、攻击阶段和动态覆盖。"
                  "版本发布说明另列附魔双计数修复及 Vantom/Kaiser Crab 的多人提示修正。"
                  " [0.114.0 更新记录](https://sts2.gg/patch-notes/v0-114-0)","",
                  "## CombatSolver 原生验证","",
                  "复用 CombatSolver 1.0.2 HotKernel 与 HK1A 独立 .NET 宿主。"
                  "上游声明兼容 0.113.0。本机已认证复用的运行产物固定为 v0.113.1。"
                  "旧适配器读入合成配方，重建原生模型、牌组和房间，随后 HotRootBuilder 导入当前战斗状态。"
                  "原生冷重放核对 RNG、牌区、卡实例、目标、回合戳、实际动作及战后结算。"
                  " [CombatSolver 1.0.2](https://github.com/Torch1230/CombatSolver/releases/tag/v1.0.2) · "
                  "[历史 HK1A 适配](hk1a-dc3a-integration.md)","",
                  "默认工程档 DOP 1、beam 96、节点上限 150,000。三条 10 秒档与一条 30 秒档仅来自已打开的工程面板。"
                  "应用层 PreCombatForecast API 允许 1–30 秒搜索，该离线 Harness 对秒级预算另设进程硬时限，本轮未运行 120 秒档。"
                  "内部包含终局存活、剩余血量及资源启发式。实际胜路以原生结果计，区分战斗锁定和兑现治疗后的 HP。"
                  "本轮控制禁药，旧执行层支持出牌及显式待选，但药水投放和常规入口遗物尚未通过同根接管。"])
    table(lines,("旧宿主正对照","预算 s","搜索 s","冷启动含搜索 s","独立冷复放 s","入口→锁定→战后 HP","动作","耗药","状态"),[
        (r["encounter"],r["budget_ms"]//1000,f'{r["search_s"]:.2f}',f'{r["solve"]["wall"]:.2f}',f'{r["replay"]["wall"]:.2f}',
         f'{r["entry_hp"]}→{r["locked_hp"]}→{r["post_hp"]}',r["actions"],r["potions_used"],r["status"])
        for r in cs["records"] if r["status"]=="verified_native_win"])
    lines.extend(["",f"对六个真实 Boss 逐一尝试旧导入器准入，{len(admission['records'])} 个均拒绝真实入口资源。"
                  "所有拒绝均报告 Unsupported synthetic relic or potion。该适配器的旧 schema 仅接受有限起始遗物和 "
                  "Flex/Dexterity 药水，且按新开局初始化 RNG。即使放宽白名单，原局运行前缀、动态资源和隐藏牌区仍需精确迁移。"
                  "5C 同根 CS 暂无已验证胜路。准入失败、超时、原生重放失败与搜索未找到胜路是独立状态。"
                  "可核验路线只提供预算下的可解性证据。","",
                  "## CEILING-1 准入判断","",
                  "JB、原生入口和独立重放已具备。SN 仍须在统一版本实现公开编码及动作逐项对齐，"
                  "CS 仍须支持真实物理根导入和药水/待选执行。两边均应先在本轮 24 个冷恢复根通过首个同根门禁，"
                  "再单独冻结后续面板。本轮完成后继续保留既有正式策略。","",
                  "## 版本指纹与复现"])
    table(lines,("外部冻结依赖","身份","SHA-256"),[(q["name"],q["version"],q["ref"]["sha256"]) for q in dependencies])
    lines.extend(["",f"共 {len(jobs)} 个有收据的 Windows Job，回收后活动工作器 "
                  f"{sum(x['active'] for x in jobs.values())}。参考 [复现与资产索引](../experiments/m1-rep-16-ceiling-0/README.md)。",""])
    (REPO/"docs"/RESULT).write_text("\n".join(lines),encoding="utf8",newline="\n")


def sha_file(path):
    data=path.read_bytes()
    if path.suffix not in {".pt",".gz",".dll",".exe",".zip",".nupkg"}:
        data=data.replace(b"\r\n",b"\n")
    return sha256(data).hexdigest()


def close():
    assert time()<cutoff("deadline") and not (OUT/"archive.json").exists()
    names=("source","jb","jb-live","roots","boss-loss-roots","compatibility","cs","cs-admission",
           "sn-model-v1.1","sn-model-v2.2","sn-play-advisor9","sn-play-official9","sn-host-advisor9")
    receipts={s:read(OUT/(s+".json")) for s in names}
    jobs={p.name:job_stats(read(p)) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(j["active"]==0 for j in jobs.values())
    assert receipts["boss-loss-roots"]["matches"]["private_equal"]==788
    assert receipts["jb"]["counts"]["verified"]==800 and receipts["jb-live"]["identical"]==24
    deps=[]
    def need(name,version,path):
        deps.append(dict(name=name,version=version,ref=pin(path)))
    need("SpireNet v2.2 源码","192d5c650e8156481db515c67fc5fa182e6c7a13",DEPS/"spirenet-v2.2.tar.gz")
    need("SpireNet v1.1 源码","ce90d109918d49ebfbe28785263a87fa56c891d8",DEPS/"spirenet-v1.1.tar.gz")
    need("SpireAdvisor 源码","5ee19efb6a881a64a13aa5c5f99d633559843925",DEPS/"spire-advisor-v1.7.4.tar.gz")
    for tag in ("v2.2","v1.1"):
        q=read(OUT/("weights-"+tag+".json"))
        need("Ironclad "+tag+" 权重",tag,ASSET/q["path"])
    need("SpireHost 运行的游戏","v0.114.0",ASSET/receipts["sn-host-advisor9"]["game"]["path"])
    need("HK1A 运行的游戏","v0.113.1",RAW/"cs-runtime/sts2.dll")
    for p in sorted((DEPS/"nuget").glob("*.nupkg")):
        need(p.name,"Microsoft .NET 9 引用包",p)
    save(OUT/"dependency-sources.json",dict(dependencies=deps,first_stage="public unmodified releases and pinned existing HK1A",
        historical_cs_source=dict(workspace_path="hk0-isolated-131d10a/upstream.zip",sha256=sha256(
        (REPO.parent/"hk0-isolated-131d10a/upstream.zip").read_bytes()).hexdigest())))
    render(receipts,jobs,deps)
    json_ledgers=[p for p in sorted(OUT.glob("*.json")) if p.name not in {"archive.json","assets.json"}]
    refs=refs_in([read(p) for p in json_ledgers])
    logs=[*RAW.glob("*.log"),*(RAW/"sn").rglob("*.log"),*(RAW/"sn/official-pilot").rglob("*-error.txt"),
          *(RAW/"cs").rglob("*.log"),*(RAW/"cs-admission").rglob("*.log")]
    for p in logs:
        q=pin(p)
        prior=refs.setdefault(q["path"],q)
        assert prior["sha256"]==q["sha256"]
    def verify(ref):
        assert time()<cutoff("deadline")
        checked(ref)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(verify,refs.values()))
    save(OUT/"assets.json",dict(files=[refs[k] for k in sorted(refs)]))
    base=read(P5C/"archive.json")["tracked"]
    for p in (P5C/"production.json",P5C/"policy-lock.json"):
        assert sha_file(p)==base[p.relative_to(REPO).as_posix()]
    local=[*OUT.glob("*.*"),*((OUT/"jobs").glob("*.json")),*HERE.glob("ceiling0_*.py"),
           *((REPO/"docs").glob("m1-rep-16-ceiling-*.md"))]
    now=datetime.now().astimezone()
    save(OUT/"archive.json",dict(base=CLOCK["base"],finished=now.isoformat(),elapsed=now.timestamp()-cutoff("start"),
        active=0,asset_count=len(refs),asset_bytes=sum(q.get("bytes",q.get("size",0)) for q in refs.values()),jobs=jobs,
        physical_root_match=788,JB_reproduced=24,SN_5C_admitted=0,CS_5C_admitted=0,
        tree={p.relative_to(REPO).as_posix():sha_file(p) for p in local if p.name!="archive.json"}))
    print("CEILING-0 archive:",len(refs),"rehashed assets, all Jobs drained",flush=True)


if __name__=="__main__":
    close()
